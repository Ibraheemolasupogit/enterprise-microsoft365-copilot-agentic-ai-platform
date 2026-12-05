param containerAppName string
@description('Single-tenant Entra tenant ID (directory ID).')
param entraTenantId string
@description('Entra application (client) ID for Easy Auth — confidential web app, not SPA.')
param entraClientId string
@description('Container App secret name holding the Entra client secret.')
param entraClientSecretName string = 'microsoft-provider-authentication-secret'
@description('Return401 rejects unauthenticated calls at the ingress; RedirectToLoginPage for browser flows only.')
@allowed(['Return401', 'RedirectToLoginPage'])
param unauthenticatedClientAction string = 'Return401'

var openIdIssuer = 'https://login.microsoftonline.com/${entraTenantId}/v2.0'

resource containerApp 'Microsoft.App/containerApps@2024-03-01' existing = {
  name: containerAppName
}

resource authConfig 'Microsoft.App/containerApps/authConfigs@2024-03-01' = {
  parent: containerApp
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

output authConfigId string = authConfig.id