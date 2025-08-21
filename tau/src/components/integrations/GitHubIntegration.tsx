'use client';

import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import {
  CodeBracketIcon,
  DocumentTextIcon,
  FolderIcon,
  LinkIcon,
  CloudArrowDownIcon,
  CheckCircleIcon,
  ExclamationCircleIcon,
  XMarkIcon
} from '@heroicons/react/24/outline';
import toast from 'react-hot-toast';

interface Repository {
  id: number;
  name: string;
  full_name: string;
  description: string;
  private: boolean;
  default_branch: string;
  language: string;
  stars: number;
  last_updated: string;
}

interface SyncStatus {
  status: 'idle' | 'syncing' | 'completed' | 'error';
  progress: number;
  message: string;
  filesProcessed?: number;
  totalFiles?: number;
}

export function GitHubIntegration() {
  const [isConnected, setIsConnected] = useState(false);
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [selectedRepo, setSelectedRepo] = useState<Repository | null>(null);
  const [repoUrl, setRepoUrl] = useState('');
  const [syncStatus, setSyncStatus] = useState<SyncStatus>({
    status: 'idle',
    progress: 0,
    message: ''
  });

  // Mock repositories for demo
  const mockRepositories: Repository[] = [
    {
      id: 1,
      name: 'test-automation-framework',
      full_name: 'company/test-automation-framework',
      description: 'Comprehensive test automation framework for web applications',
      private: false,
      default_branch: 'main',
      language: 'Python',
      stars: 45,
      last_updated: '2024-01-20'
    },
    {
      id: 2,
      name: 'api-testing-suite',
      full_name: 'company/api-testing-suite',
      description: 'REST API testing suite with automated validation',
      private: true,
      default_branch: 'main',
      language: 'JavaScript',
      stars: 23,
      last_updated: '2024-01-18'
    },
    {
      id: 3,
      name: 'documentation',
      full_name: 'company/documentation',
      description: 'Technical documentation and test specifications',
      private: false,
      default_branch: 'main',
      language: 'Markdown',
      stars: 12,
      last_updated: '2024-01-15'
    }
  ];

  const handleConnect = async () => {
    try {
      // Simulate API call to GitHub
      await new Promise(resolve => setTimeout(resolve, 1000));
      setIsConnected(true);
      setRepositories(mockRepositories);
      toast.success('Successfully connected to GitHub!');
    } catch (error) {
      toast.error('Failed to connect to GitHub');
    }
  };

  const handleDisconnect = () => {
    setIsConnected(false);
    setRepositories([]);
    setSelectedRepo(null);
    toast.info('Disconnected from GitHub');
  };

  const handleSync = async (repo: Repository) => {
    setSelectedRepo(repo);
    setSyncStatus({
      status: 'syncing',
      progress: 0,
      message: 'Initializing sync...',
      filesProcessed: 0,
      totalFiles: 156
    });

    try {
      // Simulate sync process
      const steps = [
        { progress: 20, message: 'Fetching repository contents...', files: 32 },
        { progress: 40, message: 'Processing documentation files...', files: 67 },
        { progress: 60, message: 'Extracting test specifications...', files: 98 },
        { progress: 80, message: 'Creating embeddings...', files: 134 },
        { progress: 100, message: 'Sync completed successfully!', files: 156 }
      ];

      for (const step of steps) {
        await new Promise(resolve => setTimeout(resolve, 1500));
        setSyncStatus(prev => ({
          ...prev,
          progress: step.progress,
          message: step.message,
          filesProcessed: step.files
        }));
      }

      setSyncStatus(prev => ({
        ...prev,
        status: 'completed'
      }));

      toast.success('Repository synced successfully!');
    } catch (error) {
      setSyncStatus(prev => ({
        ...prev,
        status: 'error',
        message: 'Sync failed. Please try again.'
      }));
      toast.error('Failed to sync repository');
    }
  };

  const handleAddByUrl = async () => {
    if (!repoUrl.trim()) {
      toast.error('Please enter a repository URL');
      return;
    }

    try {
      // Simulate adding repo by URL
      await new Promise(resolve => setTimeout(resolve, 1000));
      toast.success('Repository added successfully!');
      setRepoUrl('');
    } catch (error) {
      toast.error('Failed to add repository');
    }
  };

  const resetSync = () => {
    setSyncStatus({
      status: 'idle',
      progress: 0,
      message: ''
    });
    setSelectedRepo(null);
  };

  return (
    <div className="space-y-6">
      {/* Connection Status */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <CodeBracketIcon className="h-5 w-5" />
                <span>GitHub Integration</span>
              </div>
              <Badge variant={isConnected ? 'default' : 'secondary'}>
                {isConnected ? 'Connected' : 'Disconnected'}
              </Badge>
            </CardTitle>
            <CardDescription>
              Connect to GitHub to automatically sync repositories and documentation
            </CardDescription>
          </CardHeader>
          <CardContent>
            {!isConnected ? (
              <div className="text-center py-6">
                <CodeBracketIcon className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
                  Connect to GitHub
                </h3>
                <p className="text-gray-600 dark:text-gray-400 mb-4">
                  Authorize TAU to access your GitHub repositories
                </p>
                <Button onClick={handleConnect}>
                  <LinkIcon className="h-4 w-4 mr-2" />
                  Connect GitHub Account
                </Button>
              </div>
            ) : (
              <div className="flex items-center justify-between p-4 bg-green-50 dark:bg-green-900/20 rounded-lg">
                <div className="flex items-center space-x-3">
                  <CheckCircleIcon className="h-5 w-5 text-green-600" />
                  <div>
                    <p className="font-medium text-green-900 dark:text-green-100">
                      Connected to GitHub
                    </p>
                    <p className="text-sm text-green-700 dark:text-green-300">
                      {repositories.length} repositories available
                    </p>
                  </div>
                </div>
                <Button variant="outline" size="sm" onClick={handleDisconnect}>
                  Disconnect
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      </motion.div>

      {/* Add Repository by URL */}
      {isConnected && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
        >
          <Card>
            <CardHeader>
              <CardTitle>Add Repository</CardTitle>
              <CardDescription>
                Add a specific repository by URL
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex space-x-2">
                <Input
                  placeholder="https://github.com/username/repository"
                  value={repoUrl}
                  onChange={(e) => setRepoUrl(e.target.value)}
                  className="flex-1"
                />
                <Button onClick={handleAddByUrl}>
                  <CloudArrowDownIcon className="h-4 w-4 mr-2" />
                  Add
                </Button>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      )}

      {/* Sync Status */}
      <AnimatePresence>
        {syncStatus.status !== 'idle' && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
          >
            <Card className="border-blue-200 bg-blue-50/50 dark:bg-blue-900/20">
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-lg text-blue-700 dark:text-blue-300">
                    {syncStatus.status === 'syncing' && 'Syncing Repository'}
                    {syncStatus.status === 'completed' && 'Sync Completed'}
                    {syncStatus.status === 'error' && 'Sync Failed'}
                  </CardTitle>
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={resetSync}
                    className="h-6 w-6"
                  >
                    <XMarkIcon className="h-4 w-4" />
                  </Button>
                </div>
                {selectedRepo && (
                  <p className="text-sm text-blue-600 dark:text-blue-400">
                    {selectedRepo.full_name}
                  </p>
                )}
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex justify-between text-sm">
                    <span className="text-blue-600 dark:text-blue-400">
                      {syncStatus.message}
                    </span>
                    <span className="font-medium">
                      {syncStatus.filesProcessed}/{syncStatus.totalFiles} files
                    </span>
                  </div>
                  <Progress value={syncStatus.progress} className="h-2" />

                  {syncStatus.status === 'completed' && (
                    <div className="flex items-center space-x-2 text-sm text-green-600 dark:text-green-400">
                      <CheckCircleIcon className="h-4 w-4" />
                      <span>Repository successfully indexed and ready for search!</span>
                    </div>
                  )}

                  {syncStatus.status === 'error' && (
                    <div className="flex items-center space-x-2 text-sm text-red-600 dark:text-red-400">
                      <ExclamationCircleIcon className="h-4 w-4" />
                      <span>{syncStatus.message}</span>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Repository List */}
      {isConnected && repositories.length > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
        >
          <Card>
            <CardHeader>
              <CardTitle>Available Repositories</CardTitle>
              <CardDescription>
                Select repositories to sync with TAU
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {repositories.map((repo, index) => (
                  <motion.div
                    key={repo.id}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 0.3 + (index * 0.1) }}
                    className="flex items-center justify-between p-4 border border-gray-200 dark:border-gray-700 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors"
                  >
                    <div className="flex items-start space-x-3 flex-1">
                      <FolderIcon className="h-5 w-5 text-gray-500 mt-1" />
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center space-x-2 mb-1">
                          <h3 className="font-medium text-gray-900 dark:text-white truncate">
                            {repo.name}
                          </h3>
                          {repo.private && (
                            <Badge variant="secondary" className="text-xs">
                              Private
                            </Badge>
                          )}
                          <Badge variant="outline" className="text-xs">
                            {repo.language}
                          </Badge>
                        </div>
                        <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">
                          {repo.description}
                        </p>
                        <div className="flex items-center space-x-4 text-xs text-gray-500 dark:text-gray-400">
                          <span>★ {repo.stars}</span>
                          <span>Updated: {new Date(repo.last_updated).toLocaleDateString()}</span>
                          <span>Branch: {repo.default_branch}</span>
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center space-x-2">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleSync(repo)}
                        disabled={syncStatus.status === 'syncing'}
                      >
                        <CloudArrowDownIcon className="h-4 w-4 mr-2" />
                        {syncStatus.status === 'syncing' && selectedRepo?.id === repo.id
                          ? 'Syncing...'
                          : 'Sync'
                        }
                      </Button>
                    </div>
                  </motion.div>
                ))}
              </div>
            </CardContent>
          </Card>
        </motion.div>
      )}
    </div>
  );
}