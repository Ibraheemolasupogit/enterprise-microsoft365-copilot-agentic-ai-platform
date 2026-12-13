// M27 stage 1 — foundation only (no public application ingress).
targetScope = 'subscription'

@description('Dedicated NOVA deployment environment identifier (e.g. m27-demo).')
param environmentName string

@description('Azure region for temporary portfolio deployment.')
param location string = 'uksouth'

@description('Organisation cost attribution tag.')
param costCentre string = 'NOVA-PORTFOLIO-M28'

@description('Human-approved deployment identifier (e.g. DEPLOY-M27-20261129).')
param deploymentId string

@description('Sanitised subscription ID guard — workflows inject the live value at runtime only.')
param expectedSubscriptionId string = '00000000-0000-0000-0000-000000000000'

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
  deployment_stage: 'foundation'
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

output resourceGroupName string = rg.name
output containerRegistryLoginServer string = registry.outputs.loginServer
output containerRegistryId string = registry.outputs.id
output managedIdentityClientId string = identity.outputs.clientId
output managedIdentityPrincipalId string = identity.outputs.principalId
output managedIdentityResourceId string = identity.outputs.identityId
output containerAppsEnvironmentId string = containerEnvironment.outputs.environmentId
output deploymentStage string = 'foundation'
output deploymentNote string = 'Stage 1 complete — publish image and deploy stage 2 with Easy Auth before public ingress.'