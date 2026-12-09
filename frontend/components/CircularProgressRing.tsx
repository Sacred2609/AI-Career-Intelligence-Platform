"use client";

import React, { useEffect, useId, useState } from "react";

export interface CircularProgressRingProps {
  label: string;
  subtitle?: string;
  numerator: number;
  denominator: number;
  percentage?: number;
  size?: number;
  strokeWidth?: number;
}

export function CircularProgressRing({
  label,
  subtitle,
  numerator,
  denominator,
  percentage,
  size = 132,
  strokeWidth = 10,
}: CircularProgressRingProps) {
  const gradId = useId();
  const [animatedPct, setAnimatedPct] = useState(0);

  const rawPct =
    typeof percentage === "number"
      ? percentage
      : denominator > 0
      ? Math.round((numerator / denominator) * 100)
      : 0;
  const clampedPct = Math.max(0, Math.min(100, Math.round(rawPct)));

  useEffect(() => {
    const timer = requestAnimationFrame(() => {
      setAnimatedPct(clampedPct);
    });
    return () => cancelAnimationFrame(timer);
  }, [clampedPct]);

  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (animatedPct / 100) * circumference;

  return (
    <div
      tabIndex={0}
      className="group relative flex flex-col items-center justify-between rounded-2xl border border-[#29334B] bg-[#18223A] p-5 transition-all duration-300 hover:scale-[1.02] hover:border-[#7657F6]/60 hover:shadow-[0_0_24px_rgba(118,87,246,0.18)] focus:outline-none focus:ring-2 focus:ring-[#7657F6]/60 motion-reduce:transition-none"
      aria-label={`${label}: ${clampedPct}% (${numerator} of ${denominator})`}
    >
      <div className="mb-3 text-center">
        <span className="text-[11px] font-bold uppercase tracking-wider text-[#A1AEC8]">
          {label}
        </span>
      </div>

      <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90 transform">
          <defs>
            <linearGradient id={gradId} x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#7657F6" />
              <stop offset="50%" stopColor="#A78BFA" />
              <stop offset="100%" stopColor="#65D6E8" />
            </linearGradient>
          </defs>
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="transparent"
            stroke="#35415B"
            strokeWidth={strokeWidth}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="transparent"
            stroke={`url(#${gradId})`}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            className="motion-reduce:transition-none"
            style={{
              transition: "stroke-dashoffset 1.2s cubic-bezier(0.22, 1, 0.36, 1)",
            }}
          />
        </svg>

        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="font-mono text-2xl font-bold text-[#F5F7FC]">{clampedPct}%</span>
          <span className="mt-0.5 font-mono text-[11px] text-[#65D6E8] opacity-0 transition-opacity duration-200 group-hover:opacity-100 group-focus:opacity-100">
            {numerator} / {denominator}
          </span>
        </div>
      </div>

      <div className="mt-4 text-center">
        {subtitle && <p className="text-xs text-[#A1AEC8]">{subtitle}</p>}
        <p className="mt-1 font-mono text-[11px] text-[#71809D]">
          {numerator} / {denominator} completed
        </p>
      </div>
    </div>
  );
}
