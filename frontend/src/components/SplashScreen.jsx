import React, { useEffect, useState } from 'react';
import { Sprout, ShieldCheck, Satellite, Droplets, ArrowRight } from 'lucide-react';

export default function SplashScreen({ onFinish }) {
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setProgress((prev) => {
        if (prev >= 100) {
          clearInterval(timer);
          setTimeout(onFinish, 400);
          return 100;
        }
        return prev + 5;
      });
    }, 45);

    return () => clearInterval(timer);
  }, [onFinish]);

  return (
    <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-gradient-to-br from-slate-950 via-slate-900 to-emerald-950 text-white p-6 select-none overflow-hidden">
      {/* Background radial glow */}
      <div className="absolute w-96 h-96 bg-emerald-500/10 rounded-full blur-3xl -top-20 -left-20 animate-pulse pointer-events-none" />
      <div className="absolute w-96 h-96 bg-blue-500/10 rounded-full blur-3xl -bottom-20 -right-20 pointer-events-none" />

      {/* Main Branding Card */}
      <div className="relative z-10 flex flex-col items-center text-center max-w-md w-full">
        {/* Animated AgriGuard Badge */}
        <div className="relative mb-6">
          <div className="w-24 h-24 rounded-3xl bg-gradient-to-tr from-emerald-600 to-teal-400 p-0.5 shadow-2xl shadow-emerald-500/30 flex items-center justify-center animate-bounce duration-1000">
            <div className="w-full h-full bg-slate-900 rounded-[22px] flex items-center justify-center relative overflow-hidden">
              <ShieldCheck className="w-12 h-12 text-emerald-400" />
              <Sprout className="w-6 h-6 text-emerald-300 absolute bottom-3 right-3 animate-pulse" />
            </div>
          </div>
          <div className="absolute -top-2 -right-2 bg-blue-500/20 text-blue-300 border border-blue-400/30 rounded-full p-1.5 shadow-lg animate-spin" style={{ animationDuration: '8s' }}>
            <Satellite className="w-4 h-4" />
          </div>
        </div>

        {/* Title & Tagline */}
        <h1 className="text-4xl font-extrabold tracking-tight text-white mb-2">
          Agri<span className="text-emerald-400">Guard</span>
        </h1>
        <p className="text-sm font-medium text-slate-300 tracking-wide uppercase mb-8">
          Flood • Soil • Crop • Seed Intelligence
        </p>

        {/* Live system modules indicator */}
        <div className="grid grid-cols-3 gap-2 w-full mb-8 text-xs text-slate-400">
          <div className="flex items-center justify-center space-x-1.5 py-2 px-3 rounded-lg bg-slate-800/60 border border-slate-700/50">
            <Satellite className="w-3.5 h-3.5 text-blue-400" />
            <span>Sentinel STAC</span>
          </div>
          <div className="flex items-center justify-center space-x-1.5 py-2 px-3 rounded-lg bg-slate-800/60 border border-slate-700/50">
            <Droplets className="w-3.5 h-3.5 text-cyan-400" />
            <span>SoilGrids</span>
          </div>
          <div className="flex items-center justify-center space-x-1.5 py-2 px-3 rounded-lg bg-slate-800/60 border border-slate-700/50">
            <Sprout className="w-3.5 h-3.5 text-emerald-400" />
            <span>Seed AI</span>
          </div>
        </div>

        {/* Progress Bar */}
        <div className="w-full bg-slate-800/80 rounded-full h-2 mb-4 overflow-hidden border border-slate-700">
          <div
            className="bg-gradient-to-r from-emerald-500 to-teal-400 h-full transition-all duration-150 ease-out rounded-full"
            style={{ width: `${progress}%` }}
          />
        </div>

        <div className="flex justify-between items-center w-full text-xs text-slate-400 mb-6">
          <span>Initializing real agro-intelligence...</span>
          <span className="font-mono text-emerald-400">{progress}%</span>
        </div>

        {/* Fast skip button */}
        <button
          onClick={onFinish}
          className="flex items-center space-x-2 text-xs font-semibold text-slate-400 hover:text-emerald-400 transition-colors py-1 px-3 rounded-md hover:bg-slate-800/50"
        >
          <span>Skip to application</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
}
