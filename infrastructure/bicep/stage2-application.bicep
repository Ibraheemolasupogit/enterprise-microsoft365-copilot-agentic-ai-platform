// M27 stage 2 — application workload, Easy Auth, registry image digest (resource group scope).
targetScope = 'resourceGroup'

@description('Naming prefix matching stage 1 (nova-m28-{environmentName}).')
param namingPrefix string

param location string = resourceGroup().location
param tags object = resourceGroup().tags

@description('ACR image reference including digest (e.g. myregistry.azurecr.io/nova-agent-workload@sha256:...).')
param containerImage string

param buildId string

param userAssignedIdentityResourceId string
param acrLoginServer string
param managedEnvironmentId string
@secure()
param delegationSigningKey string
@secure()
param entraClientSecret string
param entraTenantId string
param entraClientId string

@description('Enable external HTTPS only when image digest and Easy Auth parameters are validated.')
param enableExternalIngress bool = true

module containerApp 'modules/container-app.bicep' = {
  name: 'acaDeploy'
  params: {
    location: location
    namingPrefix: namingPrefix
    tags: tags
    managedEnvironmentId: managedEnvironmentId
    containerImage: containerImage
    buildId: buildId
    userAssignedIdentityId: userAssignedIdentityResourceId
    acrLoginServer: acrLoginServer
    delegationSigningKey: delegationSigningKey
    entraClientSecret: entraClientSecret
    entraTenantId: entraTenantId
    entraClientId: entraClientId
    enableExternalIngress: enableExternalIngress
    configureEasyAuth: true
    unauthenticatedClientAction: 'Return401'
  }
}

output containerAppName string = containerApp.outputs.name
output containerAppFqdn string = containerApp.outputs.fqdn
output deploymentStage string = 'application'
output easyAuthConfigured bool = containerApp.outputs.easyAuthConfigured