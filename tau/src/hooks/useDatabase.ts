/**
 * Custom hook for managing database connections and validation
 */

import { useState, useCallback } from 'react'
import { testDatabaseConnection, getDatabaseConfigs, type DatabaseConfig, type DatabaseTestResponse } from '@/lib/api-client'
import toast from 'react-hot-toast'

interface DatabaseState {
  isConnecting: boolean
  isLoadingConfigs: boolean
  connectionResult: DatabaseTestResponse | null
  availableConfigs: Record<string, any> | null
  error: string | null
}

export function useDatabase() {
  const [state, setState] = useState<DatabaseState>({
    isConnecting: false,
    isLoadingConfigs: false,
    connectionResult: null,
    availableConfigs: null,
    error: null
  })

  const testConnection = useCallback(async (config: DatabaseConfig) => {
    setState(prev => ({
      ...prev,
      isConnecting: true,
      error: null,
      connectionResult: null
    }))

    try {
      const result = await testDatabaseConnection(config)
      
      setState(prev => ({
        ...prev,
        isConnecting: false,
        connectionResult: result
      }))

      if (result.status === 'success') {
        toast.success(`✅ Connected to ${config.name}`)
      } else {
        toast.error(`❌ Connection failed: ${result.message}`)
      }

      return result
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Unknown error'
      
      setState(prev => ({
        ...prev,
        isConnecting: false,
        error: errorMessage,
        connectionResult: {
          status: 'failed',
          message: errorMessage,
          database: config.database_name,
          error_details: errorMessage
        }
      }))

      toast.error(`❌ Connection error: ${errorMessage}`)
      return null
    }
  }, [])

  const loadAvailableConfigs = useCallback(async () => {
    setState(prev => ({
      ...prev,
      isLoadingConfigs: true,
      error: null
    }))

    try {
      const configs = await getDatabaseConfigs()
      
      setState(prev => ({
        ...prev,
        isLoadingConfigs: false,
        availableConfigs: configs.configs
      }))

      return configs.configs
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Failed to load configs'
      
      setState(prev => ({
        ...prev,
        isLoadingConfigs: false,
        error: errorMessage
      }))

      toast.error(`Failed to load database configs: ${errorMessage}`)
      return null
    }
  }, [])

  const resetState = useCallback(() => {
    setState({
      isConnecting: false,
      isLoadingConfigs: false,
      connectionResult: null,
      availableConfigs: null,
      error: null
    })
  }, [])

  return {
    ...state,
    testConnection,
    loadAvailableConfigs,
    resetState
  }
}