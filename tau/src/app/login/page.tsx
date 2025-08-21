'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { EyeIcon, EyeSlashIcon } from '@heroicons/react/24/outline';
import toast from 'react-hot-toast';

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const router = useRouter();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);

    try {
      // Simple validation
      if (!email || !password) {
        toast.error('Please fill in all fields');
        return;
      }

      // Mock authentication (replace with real authentication)
      if (email === 'demo@tau.com' && password === 'demo123') {
        localStorage.setItem('tau_user', JSON.stringify({
          email,
          name: 'Demo User',
          role: 'admin'
        }));
        
        toast.success('Login successful!');
        router.push('/dashboard');
      } else {
        toast.error('Invalid credentials. Try demo@tau.com / demo123');
      }
    } catch (error) {
      toast.error('Login failed. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div 
      className="min-h-screen flex items-center justify-center py-12 px-4 sm:px-6 lg:px-8 relative"
      style={{
        backgroundImage: 'url(/tau-logo.jpg)',
        backgroundSize: 'contain',
        backgroundPosition: 'center',
        backgroundRepeat: 'no-repeat',
        backgroundAttachment: 'fixed'
      }}
    >
      {/* Overlay to ensure text readability */}
      <div 
        className="absolute inset-0"
        style={{
          background: 'linear-gradient(135deg, rgba(0,0,0,0.4) 0%, rgba(0,0,0,0.6) 50%, rgba(0,0,0,0.8) 100%)'
        }}
      ></div>
      
      <div className="max-w-md w-full space-y-8 relative z-10 bg-black/20 backdrop-blur-sm rounded-2xl p-8 border border-white/20">
        <div>
          <div className="mx-auto text-center">
            <h1 className="text-4xl font-bold text-white mb-2 drop-shadow-2xl">TAU</h1>
          </div>
          <h2 className="mt-4 text-center text-2xl font-bold text-white drop-shadow-lg">
            Sign in to TAU
          </h2>
          <p className="mt-2 text-center text-sm text-gray-200 drop-shadow-lg">
            Test Automation Unit - Intelligent Testing Solutions
          </p>
        </div>
        
        <form className="mt-8 space-y-6" onSubmit={handleSubmit}>
          <div className="rounded-md -space-y-px">
            <div>
              <label htmlFor="email" className="sr-only">
                Email address
              </label>
              <input
                id="email"
                name="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="relative block w-full px-3 py-3 border border-white/20 placeholder-gray-300 text-white bg-black/30 rounded-t-md focus:outline-none focus:ring-2 focus:ring-white/50 focus:border-white/50 focus:z-10 sm:text-sm backdrop-blur-sm"
                placeholder="Email address"
              />
            </div>
            <div className="relative">
              <label htmlFor="password" className="sr-only">
                Password
              </label>
              <input
                id="password"
                name="password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="relative block w-full px-3 py-3 pr-10 border border-white/20 placeholder-gray-300 text-white bg-black/30 rounded-b-md focus:outline-none focus:ring-2 focus:ring-white/50 focus:border-white/50 focus:z-10 sm:text-sm backdrop-blur-sm"
                placeholder="Password"
              />
              <button
                type="button"
                className="absolute inset-y-0 right-0 pr-3 flex items-center"
                onClick={() => setShowPassword(!showPassword)}
              >
                {showPassword ? (
                  <EyeSlashIcon className="h-5 w-5 text-gray-300 hover:text-white" />
                ) : (
                  <EyeIcon className="h-5 w-5 text-gray-300 hover:text-white" />
                )}
              </button>
            </div>
          </div>

          <div className="flex items-center justify-between">
            <div className="flex items-center">
              <input
                id="remember-me"
                name="remember-me"
                type="checkbox"
                className="h-4 w-4 text-white focus:ring-white/50 border-white/20 bg-black/30 rounded"
              />
              <label htmlFor="remember-me" className="ml-2 block text-sm text-gray-200">
                Remember me
              </label>
            </div>

            <div className="text-sm">
              <Link
                href="/forgot-password"
                className="font-medium text-gray-200 hover:text-white"
              >
                Forgot your password?
              </Link>
            </div>
          </div>

          <div>
            <button
              type="submit"
              disabled={isLoading}
              className="group relative w-full flex justify-center py-3 px-4 border border-white/20 text-sm font-medium rounded-md text-white bg-black/40 hover:bg-black/60 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-white/50 disabled:opacity-50 disabled:cursor-not-allowed backdrop-blur-sm transition-all duration-200"
            >
              {isLoading ? 'Signing in...' : 'Sign in'}
            </button>
          </div>

          <div className="text-center">
            <span className="text-sm text-gray-200">
              Don&apos;t have an account?{' '}
              <Link
                href="/register"
                className="font-medium text-gray-200 hover:text-white"
              >
                Sign up
              </Link>
            </span>
          </div>

          {/* Demo credentials info */}
          <div className="mt-6 p-4 bg-black/30 backdrop-blur-sm rounded-md border border-white/20">
            <h3 className="text-sm font-medium text-white">Demo Credentials</h3>
            <p className="text-sm text-gray-200 mt-1">
              Email: demo@tau.com<br />
              Password: demo123
            </p>
          </div>
        </form>
      </div>
    </div>
  );
} 