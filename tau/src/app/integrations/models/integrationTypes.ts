/**
 * Type for supported integration types.
 */
export type IntegrationType = 'sql' | 'mongodb' | 'mcp' | 'contextual';

/**
 * Type for integration status.
 */
export type IntegrationStatus = 'active' | 'inactive' | 'error';

/**
 * Interface for the configuration of an integration.
 */
export interface IntegrationConfig {
  connection_string?: string;
  database_name?: string;
  collection_names?: string[];
  command?: string;
  args?: string[];
  env?: Record<string, string>;
}

/**
 * Interface for an integration.
 */
export interface Integration {
  id?: string;
  _id?: string;
  name: string;
  type: IntegrationType;
  connection_string?: string;
  config: IntegrationConfig;
  active: boolean;
  status: IntegrationStatus;
  created_at?: string;
  updated_at?: string;
  version?: string;
}

/**
 * Interface for the API response structure of an integration.
 */
export interface IntegrationPayload {
  id?: string;
  _id?: string;
  name: string;
  type: string;
  connection_string?: string;
  config: IntegrationConfig;
  active: boolean;
  status: string;
  created_at?: string;
  updated_at?: string;
  version?: string;
}
