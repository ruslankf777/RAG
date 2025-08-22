import { IntegrationType, IntegrationConfig } from '@/app/integrations/models/integrationTypes';

/**
 * Interface for the payload used when adding a new integration.
 */
export interface IntegrationPayload {
  name: string;
  type: IntegrationType;
  config: IntegrationConfig;
  active: boolean;
  overwrite_if_exists: boolean;
}
