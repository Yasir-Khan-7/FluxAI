import { useState, useCallback } from 'react'

const API_BASE = '/api'

interface ApiResponse<T> {
  success: boolean
  message?: string
  data?: T
  errors?: string[]
}

interface UseApiReturn<T> {
  data: T | null
  loading: boolean
  error: string | null
  execute: (...args: unknown[]) => Promise<T | null>
}

async function fetchApi<T>(
  endpoint: string,
  options?: RequestInit
): Promise<ApiResponse<T>> {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
    ...options,
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Request failed' }))
    throw new Error(error.detail || `HTTP ${response.status}`)
  }

  return response.json()
}

export function useApi<T>(
  endpoint: string,
  method: 'GET' | 'POST' | 'PUT' | 'DELETE' = 'GET'
): UseApiReturn<T> {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const execute = useCallback(async (body?: unknown): Promise<T | null> => {
    setLoading(true)
    setError(null)

    try {
      const response = await fetchApi<T>(endpoint, {
        method,
        body: body ? JSON.stringify(body) : undefined,
      })

      if (response.success && response.data !== undefined) {
        setData(response.data)
        return response.data
      } else {
        throw new Error(response.message || 'Request failed')
      }
    } catch (e) {
      const errorMessage = e instanceof Error ? e.message : 'Unknown error'
      setError(errorMessage)
      return null
    } finally {
      setLoading(false)
    }
  }, [endpoint, method])

  return { data, loading, error, execute }
}

// Convenience hooks for common operations
export function useSimulators() {
  return useApi<{ simulators: Simulator[]; total: number }>('/simulators')
}

export function useScenarios() {
  return useApi<{ scenarios: Scenario[]; total: number }>('/scenarios')
}

export function useMappings() {
  return useApi<{ mappings: Mapping[]; total: number; summary: MappingSummary }>('/mappings')
}

// API function exports for direct use
export const api = {
  // Simulators
  getSimulators: () => fetchApi<{ simulators: Simulator[]; total: number }>('/simulators'),
  getSimulatorDetails: (name: string) => 
    fetchApi<SimulatorDetails>(`/simulators/${name}/details`),
  createSimulator: (config: SimulatorConfig) => 
    fetchApi<Simulator>('/simulators', { method: 'POST', body: JSON.stringify(config) }),
  startSimulator: (name: string) => 
    fetchApi<Simulator>(`/simulators/${name}/start`, { method: 'POST' }),
  stopSimulator: (name: string) => 
    fetchApi<Simulator>(`/simulators/${name}/stop`, { method: 'POST' }),
  deleteSimulator: (name: string) => 
    fetchApi<void>(`/simulators/${name}`, { method: 'DELETE' }),
  getSimulatorValues: (name: string) =>
    fetchApi<{ simulator: string; values: DataPoint[] }>(`/simulators/${name}/values`),

  // Scenarios
  getScenarios: () => fetchApi<{ scenarios: Scenario[]; total: number }>('/scenarios'),
  runScenario: (name: string) => 
    fetchApi<EngineState>(`/scenarios/${name}/run`, { method: 'POST' }),
  stopScenario: () => 
    fetchApi<EngineState>('/scenarios/stop', { method: 'POST' }),
  pauseScenario: () => 
    fetchApi<EngineState>('/scenarios/pause', { method: 'POST' }),
  resumeScenario: () => 
    fetchApi<EngineState>('/scenarios/resume', { method: 'POST' }),
  getEngineState: () => 
    fetchApi<EngineState>('/scenarios/engine/state'),
  injectFault: (tag: string, faultType: string, duration?: number) =>
    fetchApi<void>('/scenarios/fault/inject', { 
      method: 'POST', 
      body: JSON.stringify({ tag, fault_type: faultType, duration }) 
    }),

  // Mappings
  getMappings: () => fetchApi<{ mappings: Mapping[]; total: number; summary: MappingSummary }>('/mappings'),
  validateMappings: () => 
    fetchApi<{ results: ValidationResult[]; summary: ValidationSummary }>('/mappings/validate', { method: 'POST' }),
  testTransform: (value: number, transform: string) =>
    fetchApi<{ input: number; transform: string; output: number }>('/mappings/transform/test', {
      method: 'POST',
      body: JSON.stringify({ value, transform })
    }),

  // Health
  getHealth: () => fetchApi<HealthStatus>('/health'),

  // Connections
  testConnection: (connection: DataSourceConnection) =>
    fetchApi<ConnectionTestResult>('/connections/test', {
      method: 'POST',
      body: JSON.stringify(connection)
    }),
  validateData: (request: DataValidationRequest) =>
    fetchApi<DataValidationResponse>('/connections/validate', {
      method: 'POST',
      body: JSON.stringify(request)
    }),
  publishData: (config: PublishConfig) =>
    fetchApi<PublishResponse>('/connections/publish', {
      method: 'POST',
      body: JSON.stringify(config)
    }),
  getCommunicationLogs: (limit?: number, protocol?: string) => {
    const params = new URLSearchParams()
    if (limit) params.append('limit', limit.toString())
    if (protocol) params.append('protocol', protocol)
    return fetchApi<CommunicationLogsResponse>(`/connections/logs?${params}`)
  },
  clearCommunicationLogs: () =>
    fetchApi<void>('/connections/logs', { method: 'DELETE' }),
  getSimulatorMessages: (name: string, limit?: number) =>
    fetchApi<SimulatorMessagesResponse>(`/connections/${name}/messages?limit=${limit || 20}`),
}

// Types
export interface Simulator {
  name: string
  type: 'opcua' | 'modbus' | 'mqtt' | 'rest'
  status: 'stopped' | 'starting' | 'running' | 'error'
  started_at: string | null
  error_message: string | null
  tags_count: number
  last_update: string | null
}

export interface SimulatorDetails extends Simulator {
  connection: ConnectionInfo
  tags: TagDetails[]
  update_interval_ms: number
}

export interface ConnectionInfo {
  protocol: string
  host?: string
  port?: number
  endpoint?: string
  namespace?: string
  broker?: string
  topic_prefix?: string
  topics?: string[]
  base_url?: string
  endpoints?: Record<string, string>
  connection_string?: string
  description?: string
  update_interval_ms: number
  [key: string]: unknown
}

export interface TagDetails {
  name: string
  data_type: string
  current_value: number | boolean | string | null
  quality: string
  last_updated: string | null
  unit?: string
  description?: string
}

export interface SimulatorConfig {
  name: string
  type: 'opcua' | 'modbus' | 'mqtt' | 'rest'
  enabled: boolean
  tags: TagDefinition[]
  update_interval_ms: number
  [key: string]: unknown
}

export interface TagDefinition {
  name: string
  data_type: string
  unit?: string
  description?: string
  initial_value?: number | boolean | string
  min_value?: number
  max_value?: number
}

export interface DataPoint {
  source: string
  tag: string
  value: number | boolean | string
  quality: string
  timestamp: string
}

export interface Scenario {
  name: string
  description?: string
  duration?: number
  loop: boolean
  time_scale: number
  steps: ScenarioStep[]
}

export interface ScenarioStep {
  time: number
  description?: string
  actions: ScenarioAction[]
}

export interface ScenarioAction {
  tag: string
  value?: number | boolean | string
  pattern?: PatternConfig
  description?: string
}

export interface PatternConfig {
  type: string
  [key: string]: unknown
}

export interface EngineState {
  scenario: string | null
  status: string
  current_step: number
  total_steps: number
  elapsed_time: number
  time_scale: number
  started_at: string | null
  error: string | null
  active_patterns: number
  simulators: string[]
}

export interface Mapping {
  id: string
  source: { simulator: string; tag: string }
  target: { server_field: string; client_field: string; database_column?: string }
  transform?: string
  validation?: MappingValidation
  enabled: boolean
  description?: string
}

export interface MappingValidation {
  min?: number
  max?: number
  alarm_low?: number
  alarm_high?: number
  required?: boolean
}

export interface MappingSummary {
  total_mappings: number
  mapping_sets: string[]
  enabled_mappings: number
  transforms_registered: string[]
}

export interface ValidationResult {
  mapping_id: string
  source_tag: string
  is_valid: boolean
  source_value: number | null
  transformed_value: number | null
  errors: string[]
  warnings: string[]
  timestamp: string
}

export interface ValidationSummary {
  total: number
  valid: number
  invalid: number
  with_warnings: number
  validation_rate: number
}

export interface HealthStatus {
  status: string
  version: string
  simulators: number
  scenarios: number
  engine_status: string
}

// Connection types
export interface DataSourceConnection {
  name: string
  type: 'opcua' | 'modbus' | 'mqtt' | 'rest'
  host: string
  port: number
  namespace?: string
  unit_id?: number
  topic_prefix?: string
  base_url?: string
}

export interface ConnectionTestResult {
  success: boolean
  connection_name: string
  protocol: string
  host: string
  port: number
  latency_ms?: number
  error?: string
  details?: Record<string, unknown>
}

export interface DataValidationRequest {
  simulator_name: string
  data_points: Array<{ tag: string; value: unknown }>
}

export interface DataValidationResponse {
  simulator: string
  total: number
  valid: number
  invalid: number
  results: DataValidationResultItem[]
}

export interface DataValidationResultItem {
  tag: string
  is_valid: boolean
  provided_value: unknown
  expected_type: string
  actual_type: string
  in_range: boolean
  min_value?: number
  max_value?: number
  errors: string[]
  warnings: string[]
}

export interface PublishConfig {
  simulator_name: string
  interval_ms: number
  data_points: Array<{ tag: string; value: unknown }>
}

export interface PublishResponse {
  simulator: string
  published: Array<{ tag: string; value: unknown; success: boolean }>
  errors: Array<{ tag: string; error: string }>
}

export interface CommunicationLog {
  direction: 'client_to_server' | 'server_to_client'
  timestamp: string
  protocol: string
  source: string
  destination: string
  message_type: string
  payload: unknown
  size_bytes: number
  latency_ms?: number
}

export interface CommunicationLogsResponse {
  logs: CommunicationLog[]
  total: number
}

export interface SimulatorMessagesResponse {
  simulator: string
  messages: Array<{
    topic: string
    payload: unknown
    qos: number
    timestamp: string
  }>
  total: number
  note?: string
}

