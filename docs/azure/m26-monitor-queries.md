# Azure Monitor queries (prepared — ingestion unverified until M27)

```kusto
ContainerAppConsoleLogs_CL
| where TimeGenerated > ago(1h)
| where Log_s contains "nova_custom_app" or Log_s contains "agent_chat"
| project TimeGenerated, Log_s
```

```kusto
ContainerAppConsoleLogs_CL
| where Log_s contains "correlation_id"
| parse Log_s with * "correlation_id\": \"" CorrelationId "\"" *
| summarize count() by CorrelationId
```

```kusto
ContainerAppConsoleLogs_CL
| where Log_s contains "graceful_shutdown" or Log_s contains "internal_rest_started"
```

Do not claim these queries return production data until M27 demonstrates Log Analytics ingestion.