param location string
param namingPrefix string
param tags object
param managedEnvironmentId string
param containerImage string
param buildId string
param userAssignedIdentityId string
param acrLoginServer string
@description('When false the app has no external HTTPS ingress (stage 2 pre-validation).')
param enableExternalIngress bool = false
@secure()
param delegationSigningKey string
@secure()
param entraClientSecret string
param entraClientSecretName string = 'microsoft-provider-authentication-secret'
param configureEasyAuth bool = true
param entraTenantId string
param entraClientId string
@allowed(['Return401', 'RedirectToLoginPage'])
param unauthenticatedClientAction string = 'Return401'

var openIdIssuer = 'https://login.microsoftonline.com/${entraTenantId}/v2.0'

resource app 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'ca-${namingPrefix}-agent'
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${userAssignedIdentityId}': {}
    }
  }
  properties: {
    managedEnvironmentId: managedEnvironmentId
    configuration: {
      ingress: {
        external: enableExternalIngress
        targetPort: 8080
        transport: 'auto'
        allowInsecure: false
      }
      registries: empty(acrLoginServer) ? [] : [
        {
          server: acrLoginServer
          identity: userAssignedIdentityId
        }
      ]
      secrets: [
        {
          name: 'delegation-signing-key'
          value: delegationSigningKey
        }
        {
          name: entraClientSecretName
          value: entraClientSecret
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'nova-agent-workload'
          image: containerImage
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: [
            {
              name: 'NOVA_RUNTIME_MODE'
              value: 'cloud'
            }
            {
              name: 'NOVA_ENTRA_AUTH_ENABLED'
              value: '1'
            }
            {
              name: 'NOVA_BUILD_ID'
              value: buildId
            }
            {
              name: 'PORT'
              value: '8080'
            }
            {
              name: 'NOVA_A2A_DELEGATION_SIGNING_KEY'
              secretRef: 'delegation-signing-key'
            }
          ]
          probes: [
            {
              type: 'Liveness'
              httpGet: {
                path: '/healthz'
                port: 8080
                scheme: 'HTTP'
              }
              periodSeconds: 30
            }
            {
              type: 'Readiness'
              httpGet: {
                path: '/readyz'
                port: 8080
                scheme: 'HTTP'
              }
              periodSeconds: 10
            }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 1
      }
    }
  }
}

resource authConfig 'Microsoft.App/containerApps/authConfigs@2024-03-01' = if (configureEasyAuth && enableExternalIngress) {
  parent: app
  name: 'current'
  properties: {
    platform: {
      enabled: true
    }
    globalValidation: {
      unauthenticatedClientAction: unauthenticatedClientAction
      excludedPaths: [
        '/healthz'
        '/readyz'
        '/.auth/login/aad/callback'
        '/.auth/logout'
        '/.auth/refresh'
      ]
    }
    httpSettings: {
      requireHttps: true
    }
    identityProviders: {
      azureActiveDirectory: {
        enabled: true
        isAutoProvisioned: false
        registration: {
          clientId: entraClientId
          clientSecretSettingName: entraClientSecretName
          openIdIssuer: openIdIssuer
        }
        validation: {
          allowedAudiences: [
            entraClientId
          ]
        }
      }
    }
  }
}

output name string = app.name
output fqdn string = app.properties.configuration.ingress.fqdn
output easyAuthConfigured bool = configureEasyAuth && enableExternalIngress