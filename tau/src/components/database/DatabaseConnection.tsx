'use client'

import { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { motion, AnimatePresence } from 'framer-motion'
import { Database, TestTube, CheckCircle, XCircle, Loader2, Cable } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Form, FormControl, FormDescription, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { useDatabase } from '@/hooks/useDatabase'

const databaseSchema = z.object({
  name: z.string().min(1, 'Connection name is required'),
  database_type: z.enum(['postgresql', 'mysql', 'sqlite', 'mongodb']),
  connection_string: z.string().min(1, 'Connection string is required'),
  database_name: z.string().min(1, 'Database name is required'),
})

type DatabaseFormData = z.infer<typeof databaseSchema>

const databaseTypes = [
  { value: 'postgresql', label: 'PostgreSQL' },
  { value: 'mysql', label: 'MySQL' },
  { value: 'sqlite', label: 'SQLite' },
  { value: 'mongodb', label: 'MongoDB' },
]

export function DatabaseConnection() {
  const { testConnection, connectionResult, isConnecting, error, resetState } = useDatabase()
  const [showResult, setShowResult] = useState(false)

  const form = useForm<DatabaseFormData>({
    resolver: zodResolver(databaseSchema),
    defaultValues: {
      name: '',
      database_type: undefined,
      connection_string: '',
      database_name: '',
    },
  })

  const onSubmit = async (data: DatabaseFormData) => {
    resetState()
    setShowResult(false)
    
    const result = await testConnection(data)
    if (result) {
      setShowResult(true)
    }
  }

  useEffect(() => {
    if (connectionResult) {
      setShowResult(true)
    }
  }, [connectionResult])

  const getConnectionStringPlaceholder = (type: string) => {
    switch (type) {
      case 'postgresql':
        return 'postgresql://username:password@localhost:5432/database'
      case 'mysql':
        return 'mysql://username:password@localhost:3306/database'
      case 'sqlite':
        return 'sqlite:///path/to/database.db'
      case 'mongodb':
        return 'mongodb://username:password@localhost:27017/database'
      default:
        return 'Enter connection string...'
    }
  }

  return (
    <div className="w-full max-w-2xl mx-auto space-y-6">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <Card>
          <CardHeader className="text-center">
            <div className="flex justify-center mb-4">
              <div className="p-3 bg-blue-100 dark:bg-blue-900 rounded-full">
                <Database className="w-8 h-8 text-blue-600 dark:text-blue-400" />
              </div>
            </div>
            <CardTitle className="text-2xl font-bold">Database Connection</CardTitle>
            <CardDescription>
              Configure and test your database connection for the TAU system
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Form {...form}>
              <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
                <FormField
                  control={form.control}
                  name="name"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Connection Name</FormLabel>
                      <FormControl>
                        <Input 
                          placeholder="My Database Connection" 
                          {...field} 
                          className="transition-all duration-200 focus:ring-2 focus:ring-blue-500"
                        />
                      </FormControl>
                      <FormDescription>
                        A friendly name for this database connection
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="database_type"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Database Type</FormLabel>
                      <Select onValueChange={field.onChange} defaultValue={field.value}>
                        <FormControl>
                          <SelectTrigger className="transition-all duration-200 focus:ring-2 focus:ring-blue-500">
                            <SelectValue placeholder="Select database type" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {databaseTypes.map((type) => (
                            <SelectItem key={type.value} value={type.value}>
                              {type.label}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      <FormDescription>
                        Choose your database management system
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="connection_string"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Connection String</FormLabel>
                      <FormControl>
                        <Input
                          placeholder={getConnectionStringPlaceholder(form.watch('database_type') || '')}
                          {...field}
                          type="password"
                          className="font-mono text-sm transition-all duration-200 focus:ring-2 focus:ring-blue-500"
                        />
                      </FormControl>
                      <FormDescription>
                        Full connection string including credentials and host information
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="database_name"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Database Name</FormLabel>
                      <FormControl>
                        <Input 
                          placeholder="tau_database" 
                          {...field} 
                          className="transition-all duration-200 focus:ring-2 focus:ring-blue-500"
                        />
                      </FormControl>
                      <FormDescription>
                        Name of the database to connect to
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <motion.div
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                >
                  <Button 
                    type="submit" 
                    disabled={isConnecting}
                    className="w-full bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 transition-all duration-200"
                  >
                    {isConnecting ? (
                      <>
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        Testing Connection...
                      </>
                    ) : (
                      <>
                        <TestTube className="w-4 h-4 mr-2" />
                        Test Connection
                      </>
                    )}
                  </Button>
                </motion.div>
              </form>
            </Form>
          </CardContent>
        </Card>
      </motion.div>

      <AnimatePresence>
        {showResult && connectionResult && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.3, ease: 'easeInOut' }}
            className="overflow-hidden"
          >
            <Card className={`border-2 ${
              connectionResult.status === 'success' 
                ? 'border-green-200 bg-green-50 dark:border-green-800 dark:bg-green-950' 
                : 'border-red-200 bg-red-50 dark:border-red-800 dark:bg-red-950'
            }`}>
              <CardContent className="pt-6">
                <div className="flex items-center gap-3 mb-4">
                  {connectionResult.status === 'success' ? (
                    <CheckCircle className="w-6 h-6 text-green-600 dark:text-green-400" />
                  ) : (
                    <XCircle className="w-6 h-6 text-red-600 dark:text-red-400" />
                  )}
                  <div>
                    <h3 className={`text-lg font-semibold ${
                      connectionResult.status === 'success' 
                        ? 'text-green-800 dark:text-green-200' 
                        : 'text-red-800 dark:text-red-200'
                    }`}>
                      {connectionResult.status === 'success' ? 'Connection Successful' : 'Connection Failed'}
                    </h3>
                    <p className={`text-sm ${
                      connectionResult.status === 'success' 
                        ? 'text-green-600 dark:text-green-400' 
                        : 'text-red-600 dark:text-red-400'
                    }`}>
                      {connectionResult.message}
                    </p>
                  </div>
                </div>

                {connectionResult.status === 'success' && connectionResult.details && (
                  <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: 0.2 }}
                    className="mt-4 p-4 bg-white dark:bg-gray-900 rounded-lg border"
                  >
                    <h4 className="font-medium text-gray-900 dark:text-gray-100 mb-2 flex items-center gap-2">
                      <Cable className="w-4 h-4" />
                      Connection Details
                    </h4>
                    <div className="text-sm text-gray-600 dark:text-gray-400 space-y-1">
                      <p><strong>Database:</strong> {connectionResult.database}</p>
                      {connectionResult.details.version && (
                        <p><strong>Version:</strong> {connectionResult.details.version}</p>
                      )}
                      {connectionResult.details.host && (
                        <p><strong>Host:</strong> {connectionResult.details.host}</p>
                      )}
                      {connectionResult.details.tables_count !== undefined && (
                        <p><strong>Tables:</strong> {connectionResult.details.tables_count}</p>
                      )}
                    </div>
                  </motion.div>
                )}

                {connectionResult.status === 'failed' && connectionResult.error_details && (
                  <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: 0.2 }}
                    className="mt-4 p-4 bg-white dark:bg-gray-900 rounded-lg border border-red-200 dark:border-red-800"
                  >
                    <h4 className="font-medium text-gray-900 dark:text-gray-100 mb-2">
                      Error Details
                    </h4>
                    <pre className="text-sm text-red-600 dark:text-red-400 whitespace-pre-wrap font-mono">
                      {connectionResult.error_details}
                    </pre>
                  </motion.div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>

      {error && !connectionResult && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <Card className="border-red-200 bg-red-50 dark:border-red-800 dark:bg-red-950">
            <CardContent className="pt-6">
              <div className="flex items-center gap-3">
                <XCircle className="w-6 h-6 text-red-600 dark:text-red-400" />
                <div>
                  <h3 className="text-lg font-semibold text-red-800 dark:text-red-200">
                    Error
                  </h3>
                  <p className="text-sm text-red-600 dark:text-red-400">
                    {error}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      )}
    </div>
  )
}