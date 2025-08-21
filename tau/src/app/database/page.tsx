'use client'

import { motion } from 'framer-motion'
import { DatabaseConnection } from '@/components/database'

export default function DatabasePage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-900 dark:to-gray-800">
      <div className="container mx-auto px-4 py-12">
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="text-center mb-12"
        >
          <h1 className="text-4xl font-bold text-gray-900 dark:text-gray-100 mb-4">
            Database Configuration
          </h1>
          <p className="text-lg text-gray-600 dark:text-gray-300 max-w-2xl mx-auto">
            Set up and test your database connections for the TAU intelligent testing platform.
            Connect to SQL databases or MongoDB to store your test data and results.
          </p>
        </motion.div>

        <DatabaseConnection />
      </div>
    </div>
  )
}