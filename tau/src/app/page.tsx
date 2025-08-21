'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';

export default function Home() {
  const router = useRouter();

  useEffect(() => {
    // Check if user is already logged in
    const user = localStorage.getItem('tau_user');
    if (user) {
      router.push('/dashboard');
    } else {
      router.push('/login');
    }
  }, [router]);

  return (
    <div 
      className="min-h-screen flex items-center justify-center bg-gray-50 relative"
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
      
      <div className="text-center relative z-10 bg-black/20 backdrop-blur-sm rounded-2xl p-8 border border-white/20">
        <h1 className="text-6xl font-bold text-white mb-4 drop-shadow-2xl">TAU</h1>
        <p className="text-white text-xl mb-2 drop-shadow-lg font-medium">Test Automation Unit</p>
        <p className="text-sm text-gray-200 mt-4 drop-shadow-lg">Loading...</p>
      </div>
    </div>
  );
}
