// Compile-safe aggregate template — M27 live provisioning uses stage1-foundation.bicep and stage2-application.bicep.
targetScope = 'subscription'

param environmentName string
param location string = 'uksouth'
param costCentre string = 'NOVA-PORTFOLIO-M28'
param deploymentId string = 'DEPLOY-COMPILE-ONLY'
param expectedSubscriptionId string = '00000000-0000-0000-0000-000000000000'
param containerImage string = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'
param buildId string = 'unversioned-m27a1'
param entraTenantId string = '00000000-0000-0000-0000-000000000001'
param entraClientId string = '00000000-0000-0000-0000-000000000002'
@secure()
param entraClientSecret string = 'compile-placeholder'
@secure()
param delegationSigningKey string = 'compile-placeholder-signing-key'

var namingPrefix = 'nova-m28-${environmentName}'
var resourceGroupName = 'rg-${namingPrefix}-${location}'
var acrName = take('novam28${replace(environmentName, '-', '')}', 50)

var commonTags = {
  organisation: 'NOVA Healthcare Services (fictional)'
  programme: 'enterprise-microsoft365-copilot-agentic-ai-platform'
  milestone: 'M27'
  environment: environmentName
  cost_centre: costCentre
  deployment_owner: 'portfolio-engineering'
  deployment_id: deploymentId
  teardown_planned: 'M28'
  synthetic_data_only: 'true'
  expected_subscription_guard: expectedSubscriptionId
}

resource rg 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: resourceGroupName
  location: location
  tags: commonTags
}

module logAnalytics 'modules/log-analytics.bicep' = {
  name: 'logDeploy'
  scope: rg
  params: {
    location: location
    namingPrefix: namingPrefix
    tags: commonTags
  }
}

module identity 'modules/managed-identity.bicep' = {
  name: 'idDeploy'
  scope: rg
  params: {
    location: location
    namingPrefix: namingPrefix
    tags: commonTags
  }
}

module registry 'modules/container-registry.bicep' = {
  name: 'acrDeploy'
  scope: rg
  params: {
    location: location
    namingPrefix: namingPrefix
    registryName: acrName
    tags: commonTags
  }
}

module containerEnvironment 'modules/container-apps-environment.bicep' = {
  name: 'caeDeploy'
  scope: rg
  params: {
    location: location
    namingPrefix: namingPrefix
    tags: commonTags
    logAnalyticsCustomerId: logAnalytics.outputs.customerId
    logAnalyticsWorkspaceId: logAnalytics.outputs.id
  }
}

module acrPull 'modules/acr-pull-role.bicep' = {
  name: 'acrPullDeploy'
  scope: rg
  dependsOn: [
    registry
    identity
  ]
  params: {
    registryName: acrName
    containerRegistryResourceId: registry.outputs.id
    managedIdentityPrincipalId: identity.outputs.principalId
  }
}

module containerApp 'modules/container-app.bicep' = {
  name: 'acaDeploy'
  scope: rg
  params: {
    location: location
    namingPrefix: namingPrefix
    tags: commonTags
    managedEnvironmentId: containerEnvironment.outputs.environmentId
    containerImage: containerImage
    buildId: buildId
    userAssignedIdentityId: identity.outputs.identityId
    acrLoginServer: registry.outputs.loginServer
    delegationSigningKey: delegationSigningKey
    entraClientSecret: entraClientSecret
    entraTenantId: entraTenantId
    entraClientId: entraClientId
    enableExternalIngress: false
    configureEasyAuth: false
  }
}

output resourceGroupName string = rg.name
output containerAppName string = containerApp.outputs.name
output containerRegistryLoginServer string = registry.outputs.loginServer
output managedIdentityPrincipalId string = identity.outputs.principalId
output deploymentNote string = 'Compile aggregate — use stage1/stage2 scripts for live M27 deployment.'