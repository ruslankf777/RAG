'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/components/layout/DashboardLayout';
import SimpleChatInterface from '@/components/chat/SimpleChatInterface';
import AgentStatus from '@/components/chat/AgentStatus';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { motion } from 'framer-motion';
import { 
  ChatBubbleLeftRightIcon,
  DocumentTextIcon, 
  CircleStackIcon,
  CogIcon,
  ChartBarIcon,
  ClockIcon,
  CheckCircleIcon
} from '@heroicons/react/24/outline';

interface DashboardStats {
  totalQueries: number;
  activeAgents: number;
  successRate: number;
  avgResponseTime: number;
  documentsIndexed: number;
  testsGenerated: number;
}

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats>({
    totalQueries: 127,
    activeAgents: 3,
    successRate: 98.5,
    avgResponseTime: 1.2,
    documentsIndexed: 1456,
    testsGenerated: 892
  });
  const [showChat, setShowChat] = useState(false);
  const [currentAgent, setCurrentAgent] = useState('TAU Supervisor');
  const [isAgentThinking, setIsAgentThinking] = useState(false);

  // Simulate stats updates
  useEffect(() => {
    const interval = setInterval(() => {
      setStats(prev => ({
        ...prev,
        totalQueries: prev.totalQueries + Math.floor(Math.random() * 3),
        avgResponseTime: Math.round((prev.avgResponseTime + (Math.random() - 0.5) * 0.1) * 10) / 10
      }));
    }, 30000);
    
    return () => clearInterval(interval);
  }, []);

  // Handle agent status updates from chat
  const handleAgentChange = (agentName: string, thinking: boolean) => {
    setCurrentAgent(agentName);
    setIsAgentThinking(thinking);
  };

  // Handle navigation back to dashboard
  const handleBackToDashboard = () => {
    setShowChat(false);
    setCurrentAgent('TAU Supervisor');
    setIsAgentThinking(false);
  };

  const cardVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: { 
      opacity: 1,
      y: 0,
      transition: {
        duration: 0.5,
        ease: [0.25, 0.1, 0.25, 1.0] as const
      }
    },
    hover: {
      scale: 1.02,
      transition: { duration: 0.2 }
    }
  };

  const statsCards = [
    {
      title: "Total Queries",
      value: stats.totalQueries,
      icon: ChatBubbleLeftRightIcon,
      color: "bg-blue-500",
      change: "+12%",
      changeType: "positive" as const
    },
    {
      title: "Active Agents", 
      value: stats.activeAgents,
      icon: CogIcon,
      color: "bg-green-500",
      change: "+2",
      changeType: "positive" as const
    },
    {
      title: "Success Rate",
      value: `${stats.successRate}%`,
      icon: CheckCircleIcon,
      color: "bg-emerald-500",
      change: "+0.5%",
      changeType: "positive" as const
    },
    {
      title: "Avg Response Time",
      value: `${stats.avgResponseTime}s`,
      icon: ClockIcon,
      color: "bg-amber-500",
      change: "-0.2s",
      changeType: "positive" as const
    },
    {
      title: "Documents Indexed",
      value: stats.documentsIndexed,
      icon: DocumentTextIcon,
      color: "bg-purple-500",
      change: "+89",
      changeType: "positive" as const
    },
    {
      title: "Tests Generated",
      value: stats.testsGenerated,
      icon: ChartBarIcon,
      color: "bg-indigo-500",
      change: "+156",
      changeType: "positive" as const
    }
  ];

  if (showChat) {
    return (
      <DashboardLayout>
        <div className="h-full p-6">
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 h-full">
            {/* Chat Interface - Takes up 3/4 of the space */}
            <div className="lg:col-span-3">
              <SimpleChatInterface 
                maxHeight="600px"
                showTimestamps={true}
                placeholder="Ask me about requirements, testing, or anything else..."
                className="h-full shadow-lg"
                onAgentChange={handleAgentChange}
              />
            </div>
            
            {/* Agent Status Panel - Compact bar matching chat header */}
            <div className="lg:col-span-1">
              <AgentStatus 
                agentName={currentAgent}
                isThinking={isAgentThinking}
              />
            </div>
          </div>
          
          {/* Back to Dashboard Button - positioned to avoid sidebar */}
          <button 
            onClick={handleBackToDashboard}
            className="fixed bottom-6 right-6 z-50 bg-indigo-600 text-white px-4 py-2 rounded-lg shadow-lg hover:bg-indigo-700 transition-colors flex items-center gap-2"
          >
            <span>←</span>
            <span>Back to Dashboard</span>
          </button>
        </div>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout>
      <div className="p-6 space-y-6">
        {/* Header */}
        <motion.div 
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex flex-col sm:flex-row sm:items-center sm:justify-between"
        >
          <div>
            <h1 className="text-2xl font-bold text-gray-900">TAU Dashboard</h1>
            <p className="text-gray-600">Monitor your Test Automation Unit performance and activity</p>
          </div>
          <div className="flex gap-3">
            <motion.button
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={() => window.location.href = '/chat'}
              className="mt-4 sm:mt-0 bg-blue-600 text-white px-6 py-2 rounded-lg shadow-sm hover:bg-blue-700 transition-colors flex items-center space-x-2"
            >
              <ChatBubbleLeftRightIcon className="h-5 w-5" />
              <span>Full Chat</span>
            </motion.button>
            <motion.button
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={() => setShowChat(true)}
              className="mt-4 sm:mt-0 bg-indigo-600 text-white px-6 py-2 rounded-lg shadow-sm hover:bg-indigo-700 transition-colors flex items-center space-x-2"
            >
              <ChatBubbleLeftRightIcon className="h-5 w-5" />
              <span>Quick Chat</span>
            </motion.button>
          </div>
        </motion.div>

        {/* Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
          {statsCards.map((card, index) => {
            const Icon = card.icon;
            return (
              <motion.div
                key={card.title}
                custom={index}
                initial="hidden"
                animate="visible"
                whileHover="hover"
                variants={cardVariants}
              >
                <Card className="relative overflow-hidden">
                  <CardHeader className="flex flex-row items-center justify-between pb-2">
                    <CardTitle className="text-sm font-medium text-gray-600">
                      {card.title}
                    </CardTitle>
                    <div className={`p-2 rounded-md ${card.color} text-white`}>
                      <Icon className="h-5 w-5" />
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold text-gray-900 mb-1">
                      {typeof card.value === 'number' ? card.value.toLocaleString() : card.value}
                    </div>
                    <div className="flex items-center space-x-1">
                      <Badge 
                        variant={card.changeType === 'positive' ? 'default' : 'destructive'}
                        className="text-xs"
                      >
                        {card.change}
                      </Badge>
                      <span className="text-xs text-gray-500">vs last week</span>
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            );
          })}
        </div>

        {/* Agent Status and Quick Actions */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.3 }}
          >
            <AgentStatus 
              agentName={currentAgent}
              isThinking={isAgentThinking}
              className="h-full"
            />
          </motion.div>
          
          {/* Quick Actions Card */}
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.4 }}
          >
            <Card className="h-full">
              <CardHeader>
                <CardTitle>Quick Actions</CardTitle>
                <CardDescription>Frequently used operations</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {[
                  { name: 'Upload Documents', icon: DocumentTextIcon, href: '/indexing' },
                  { name: 'Database Management', icon: CircleStackIcon, href: '/database' },
                  { name: 'System Settings', icon: CogIcon, href: '/settings' },
                  { name: 'View Integrations', icon: ChartBarIcon, href: '/integrations' }
                ].map((action) => {
                  const Icon = action.icon;
                  return (
                    <motion.button
                      key={action.name}
                      whileHover={{ scale: 1.02, x: 4 }}
                      whileTap={{ scale: 0.98 }}
                      className="w-full flex items-center space-x-3 p-3 rounded-lg border border-gray-200 hover:border-indigo-300 hover:bg-indigo-50 transition-colors text-left"
                      onClick={() => window.location.href = action.href}
                    >
                      <Icon className="h-5 w-5 text-gray-500" />
                      <span className="text-sm font-medium text-gray-700">{action.name}</span>
                    </motion.button>
                  );
                })}
              </CardContent>
            </Card>
          </motion.div>
        </div>

        {/* Recent Activity */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5 }}
        >
          <Card>
            <CardHeader>
              <CardTitle>Recent Activity</CardTitle>
              <CardDescription>Latest system events and agent actions</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {[
                  { time: '2 minutes ago', action: 'Document indexed successfully', agent: 'Indexing Service', type: 'success' },
                  { time: '5 minutes ago', action: 'Test cases generated for patient module', agent: 'Test Generation Agent', type: 'success' },
                  { time: '12 minutes ago', action: 'Compliance check completed', agent: 'Compliance Testing Agent', type: 'success' },
                  { time: '18 minutes ago', action: 'New query processed', agent: 'TAU Supervisor', type: 'info' },
                  { time: '25 minutes ago', action: 'Risk assessment updated', agent: 'Risk-Based Testing Agent', type: 'info' }
                ].map((activity, index) => (
                  <motion.div
                    key={index}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 0.6 + (index * 0.1) }}
                    className="flex items-start space-x-3 p-3 rounded-lg hover:bg-gray-50 transition-colors"
                  >
                    <div className={`w-2 h-2 rounded-full mt-2 ${
                      activity.type === 'success' ? 'bg-green-500' :
                      activity.type === 'error' ? 'bg-red-500' : 'bg-blue-500'
                    }`} />
                    <div className="flex-1">
                      <p className="text-sm text-gray-900">{activity.action}</p>
                      <div className="flex items-center space-x-2 mt-1">
                        <span className="text-xs text-gray-500">{activity.agent}</span>
                        <span className="text-xs text-gray-400">•</span>
                        <span className="text-xs text-gray-500">{activity.time}</span>
                      </div>
                    </div>
                  </motion.div>
                ))}
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </DashboardLayout>
  );
}