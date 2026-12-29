# Integration Guide (Connecting External APIs Later)

`gslides-seo-report-automator` v2.2.0 keeps external API connections decoupled behind `backend/integrations/`.

## Connecting a New Provider

1. Subclass `BaseProviderAdapter` in `backend/integrations/base_adapter.py`:
   ```python
   from backend.integrations.base_adapter import AdapterConfig, BaseProviderAdapter

   class SEMrushAdapter(BaseProviderAdapter):
       def fetch_metrics(self, params):
           # Call external API using credentials from environment variables
           return {"provider": self.config.provider_name, "metrics": {...}}
   ```
2. Register the adapter in `AdapterRegistry`:
   ```python
   from backend.integrations.registry import AdapterRegistry

   registry = AdapterRegistry()
   registry.register("semrush", SEMrushAdapter(AdapterConfig(provider_name="semrush")))
   ```
3. Feed normalized data into `run_backend_pipeline(payload)` in `backend/orchestration/pipeline.py`.

## Security Reminders
- Load API keys/tokens strictly from environment variables (never commit them).
- Use `backend.core.security.validate_external_url()` for any user-supplied URLs.
- Use `backend.core.security.redact_secrets()` before logging external responses.
