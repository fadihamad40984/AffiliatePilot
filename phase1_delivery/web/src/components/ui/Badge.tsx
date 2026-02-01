import React from 'react';

interface BadgeProps {
    children: React.ReactNode;
    variant?: 'default' | 'success' | 'warning' | 'error' | 'running';
}

export function Badge({ children, variant = 'default' }: BadgeProps) {
    const styles = {
        default: "bg-slate-800 text-slate-300 border border-slate-700",
        success: "bg-green-500/15 text-green-400 border border-green-500/30",
        warning: "bg-amber-500/15 text-amber-400 border border-amber-500/30",
        error: "bg-red-500/15 text-red-400 border border-red-500/30",
        running: "bg-blue-500/15 text-blue-400 border border-blue-500/30 animate-pulse",
    };

    return (
        <span className={`inline-flex items-center px-3 py-1.5 rounded-lg text-xs font-semibold border transition-colors duration-200 ${styles[variant]}`}>
            {children}
        </span>
    );
}
