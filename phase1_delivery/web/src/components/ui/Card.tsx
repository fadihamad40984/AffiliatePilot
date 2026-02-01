import React from 'react';

interface CardProps {
    children: React.ReactNode;
    className?: string;
}

export function Card({ children, className = '' }: CardProps) {
    return (
        <div className={`bg-gradient-to-br from-slate-900 to-slate-950 border border-slate-800 rounded-2xl transition-all duration-300 ${className}`}>
            {children}
        </div>
    );
}
