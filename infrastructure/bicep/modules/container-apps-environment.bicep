param location string
param namingPrefix string
param tags object
param logAnalyticsCustomerId string
@description('Log Analytics workspace resource ID — shared key resolved in-module via listKeys (not exported).')
param logAnalyticsWorkspaceId string

var logAnalyticsSharedKey = listKeys(logAnalyticsWorkspaceId, '2023-09-01').primarySharedKey

resource env 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: 'cae-${namingPrefix}'
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalyticsCustomerId
        sharedKey: logAnalyticsSharedKey
      }
    }
    zoneRedundant: false
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
  }
}

output environmentId string = env.id
output environmentName string = env.name