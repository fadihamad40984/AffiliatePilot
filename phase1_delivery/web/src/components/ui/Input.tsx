import React from 'react';

export function Input(props: React.InputHTMLAttributes<HTMLInputElement>) {
    return (
        <input
            className={`w-full bg-slate-950/60 border border-slate-800 rounded-lg px-4 py-3 text-slate-100 placeholder-slate-500 font-medium transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-500 hover:border-slate-700 disabled:opacity-50 disabled:cursor-not-allowed ${props.className || ''}`}
            {...props}
        />
    );
}
