param location string
param namingPrefix string
param tags object

resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'log-${namingPrefix}'
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
    features: {
      enableLogAccessUsingOnlyResourcePermissions: true
    }
  }
}

output customerId string = workspace.properties.customerId
output primarySharedKey string = listKeys(workspace.id, workspace.apiVersion).primarySharedKey
output id string = workspace.id