targetScope = 'subscription'

@description('Dedicated NOVA deployment environment identifier (e.g. m27-demo).')
param environmentName string

@description('Azure region for temporary portfolio deployment.')
param location string = 'uksouth'

@description('Organisation cost attribution tag.')
param costCentre string = 'NOVA-PORTFOLIO-M28'

@description('Sanitised subscription ID guard — deployment workflows must inject the live value at runtime only.')
param expectedSubscriptionId string = '00000000-0000-0000-0000-000000000000'

@description('Container image digest or tag pushed to ACR (set during M27 only).')
param containerImage string = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'

@description('Optional build id surfaced to the application.')
param buildId string = 'unversioned-m26'

var namingPrefix = 'nova-m28-${environmentName}'
var resourceGroupName = 'rg-${namingPrefix}-${location}'
var acrName = take('novam28${replace(environmentName, '-', '')}', 50)
var commonTags = {
  organisation: 'NOVA Healthcare Services (fictional)'
  programme: 'enterprise-microsoft365-copilot-agentic-ai-platform'
  milestone: 'M26'
  environment: environmentName
  cost_centre: costCentre
  deployment_owner: 'portfolio-engineering'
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

module containerApp 'modules/container-app.bicep' = {
  name: 'acaDeploy'
  scope: rg
  params: {
    location: location
    namingPrefix: namingPrefix
    tags: commonTags
    logAnalyticsCustomerId: logAnalytics.outputs.customerId
    logAnalyticsSharedKey: logAnalytics.outputs.primarySharedKey
    containerImage: containerImage
    buildId: buildId
    userAssignedIdentityId: identity.outputs.identityId
    acrLoginServer: registry.outputs.loginServer
  }
}

output resourceGroupName string = rg.name
output containerAppName string = containerApp.outputs.name
output containerRegistryLoginServer string = registry.outputs.loginServer
output managedIdentityPrincipalId string = identity.outputs.principalId
output deploymentNote string = 'Bicep compilation only in M26 — no live deployment.'