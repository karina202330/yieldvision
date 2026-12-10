import React from 'react';
import { GraduationCap, User, Users } from 'lucide-react';

interface ProjectInfoBannerProps {
  className?: string;
}

export const ProjectInfoBanner: React.FC<ProjectInfoBannerProps> = ({ className = '' }) => {
  return (
    <div
      className={`
        relative w-full rounded-[22px] sm:rounded-[26px] overflow-hidden
        bg-[#FAF9F5] dark:bg-[#07251B]
        border border-[#E4EAE0] dark:border-emerald-500/20
        shadow-[0_4px_25px_rgba(7,59,42,0.06)]
        transition-colors duration-200 select-none
        ${className}
      `}
    >
      {/* =========================================================================
          BACKGROUND ARTWORK: Subtle landscape, crop fields and sugarcane leaves
          ========================================================================= */}

      {/* 1. Photographic Crop Field & Landscape Layer (Right side) */}
      <div 
        className="absolute right-0 top-0 bottom-0 w-full sm:w-2/3 lg:w-1/2 pointer-events-none overflow-hidden select-none"
        aria-hidden="true"
      >
        <img
          src="/images/sugarcane_field.jpg"
          alt=""
          className="w-full h-full object-cover object-right opacity-[0.45] dark:opacity-[0.22] mix-blend-multiply dark:mix-blend-luminosity scale-105"
          style={{
            maskImage: 'linear-gradient(to right, transparent 0%, rgba(0,0,0,0.05) 15%, rgba(0,0,0,0.5) 45%, black 85%)',
            WebkitMaskImage: 'linear-gradient(to right, transparent 0%, rgba(0,0,0,0.05) 15%, rgba(0,0,0,0.5) 45%, black 85%)',
          }}
        />
        {/* Soft radial sunbeam & daylight wash blending landscape into cream base */}
        <div
          className="absolute inset-0 bg-gradient-to-r from-[#FAF9F5] via-[#FAF9F5]/70 to-transparent dark:from-[#07251B] dark:via-[#07251B]/75 dark:to-transparent"
        />
      </div>

      {/* 2. Soft Green Curved Decorative Elements Along The Bottom (Terrace Waves) */}
      <svg
        className="absolute bottom-0 left-0 w-full h-10 sm:h-14 lg:h-16 pointer-events-none select-none z-0"
        viewBox="0 0 1200 80"
        fill="none"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        {/* Deepest/farthest soft terrace wave */}
        <path
          d="M0,58 C220,38 480,72 820,44 C1000,30 1120,46 1200,38 L1200,80 L0,80 Z"
          className="fill-[#EBF3EC] dark:fill-[#083023]/60"
        />
        {/* Middle soft mint terrace wave */}
        <path
          d="M0,66 C180,48 440,76 740,56 C960,42 1100,60 1200,52 L1200,80 L0,80 Z"
          className="fill-[#DCEDDF] dark:fill-[#0A392A]/70"
        />
        {/* Forefront soft sage terrace wave */}
        <path
          d="M0,72 C240,62 520,78 860,66 C1040,58 1140,68 1200,64 L1200,80 L0,80 Z"
          className="fill-[#CCE5D1] dark:fill-[#0C4332]/80"
        />
      </svg>

      {/* 3. Foreground Sugarcane Leaves on Far Right (Crisp SVG matching reference image) */}
      <div 
        className="absolute right-0 top-0 bottom-0 w-24 sm:w-40 lg:w-52 xl:w-64 pointer-events-none z-10 overflow-hidden opacity-85 sm:opacity-100"
        aria-hidden="true"
      >
        <svg
          viewBox="0 0 300 240"
          fill="none"
          className="w-full h-full object-cover object-right"
          preserveAspectRatio="xMaxYMax slice"
        >
          <defs>
            <linearGradient id="leafGrad1" x1="0%" y1="100%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#2E6C36" />
              <stop offset="45%" stopColor="#489842" />
              <stop offset="100%" stopColor="#6DBB4F" />
            </linearGradient>
            <linearGradient id="leafGrad2" x1="0%" y1="100%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#1B4E28" />
              <stop offset="50%" stopColor="#3C8539" />
              <stop offset="100%" stopColor="#5AA743" />
            </linearGradient>
            <linearGradient id="leafGrad3" x1="0%" y1="100%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#225A2F" />
              <stop offset="60%" stopColor="#46943C" />
              <stop offset="100%" stopColor="#68B44A" />
            </linearGradient>
            <linearGradient id="leafGrad4" x1="0%" y1="100%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#184323" />
              <stop offset="60%" stopColor="#2F7533" />
              <stop offset="100%" stopColor="#4E9F3D" />
            </linearGradient>
          </defs>

          {/* Leaf 1: Long main curving stalk arching into frame from right bottom */}
          <path
            d="M 285 240 C 275 160, 240 90, 160 55 C 130 42, 85 45, 60 58 C 100 50, 155 58, 205 92 C 255 125, 275 180, 292 240 Z"
            fill="url(#leafGrad1)"
            opacity="0.95"
          />
          {/* Leaf 1 center vein */}
          <path
            d="M 288 240 C 275 165, 235 98, 160 55 C 130 42, 85 45, 60 58"
            stroke="#8EE06F"
            strokeWidth="1.2"
            strokeLinecap="round"
            opacity="0.75"
          />

          {/* Leaf 2: Secondary blade arching higher towards top right */}
          <path
            d="M 292 240 C 285 140, 270 70, 230 25 C 215 9, 185 0, 155 5 C 185 8, 215 22, 240 50 C 270 85, 285 155, 298 240 Z"
            fill="url(#leafGrad2)"
            opacity="0.9"
          />

          {/* Leaf 3: Lower drooping arched leaf blade */}
          <path
            d="M 270 240 C 250 180, 210 135, 140 115 C 100 105, 50 118, 20 138 C 65 122, 120 118, 175 135 C 225 152, 255 190, 275 240 Z"
            fill="url(#leafGrad3)"
            opacity="0.92"
          />
          {/* Leaf 3 center vein */}
          <path
            d="M 272 240 C 248 182, 205 136, 140 115 C 100 105, 50 118, 20 138"
            stroke="#9AEB7D"
            strokeWidth="1"
            strokeLinecap="round"
            opacity="0.65"
          />

          {/* Leaf 4: Foreground tall leaf arching outwards */}
          <path
            d="M 300 240 C 295 190, 290 130, 275 80 C 265 48, 250 20, 230 2 C 245 15, 260 40, 272 75 C 288 125, 296 180, 300 240 Z"
            fill="url(#leafGrad4)"
            opacity="0.85"
          />
        </svg>
      </div>

      {/* =========================================================================
          CONTENT SECTION: Native interactive components and typographic layout
          ========================================================================= */}
      <div className="relative z-10 p-5 sm:p-6 sm:pr-28 md:pr-36 lg:p-7 lg:pr-44 xl:py-7 xl:pl-8 xl:pr-52">
        {/* Top Content Row: Logo Badge + Title & Subtitle */}
        <div className="flex flex-col sm:flex-row sm:items-center gap-4 sm:gap-5 lg:gap-6">
          {/* Agricultural Sprout & Furrow Logo Badge */}
          <div className="flex items-center gap-4 sm:gap-5 shrink-0">
            <div className="w-14 h-14 sm:w-16 sm:h-16 lg:w-[68px] lg:h-[68px] rounded-[18px] sm:rounded-2xl bg-[#133E26] dark:bg-emerald-800 flex items-center justify-center shadow-[0_6px_20px_rgba(19,62,38,0.22)] shrink-0 group">
              <svg
                viewBox="0 0 48 48"
                fill="none"
                className="w-8 h-8 sm:w-9 sm:h-9 text-white transition-transform duration-300 group-hover:scale-105"
                aria-hidden="true"
              >
                {/* Central Seedling Stem */}
                <path
                  d="M24 29V17"
                  stroke="#FFFFFF"
                  strokeWidth="2.75"
                  strokeLinecap="round"
                />
                {/* Left Sprout Leaf */}
                <path
                  d="M24 23C20.5 22 15 18 16 11C20.5 11 24 15 24 19.5"
                  fill="#FFFFFF"
                  stroke="#FFFFFF"
                  strokeWidth="0.75"
                  strokeLinejoin="round"
                />
                {/* Right Sprout Leaf */}
                <path
                  d="M24 20C26.5 17.5 32.5 14 35.5 17.5C35.5 21.5 30.5 24.5 24 23.5"
                  fill="#FFFFFF"
                  stroke="#FFFFFF"
                  strokeWidth="0.75"
                  strokeLinejoin="round"
                />
                {/* Upper Cultivated Furrow Contour */}
                <path
                  d="M11 34C17 29.5 31 29.5 37 34"
                  stroke="#FFFFFF"
                  strokeWidth="2.75"
                  strokeLinecap="round"
                />
                {/* Lower Cultivated Furrow Contour */}
                <path
                  d="M7 40.5C15.5 34.5 32.5 34.5 41 40.5"
                  stroke="#FFFFFF"
                  strokeWidth="2.75"
                  strokeLinecap="round"
                />
              </svg>
            </div>

            {/* Vertical Divider next to Logo Badge */}
            <div 
              className="hidden sm:block w-[1.5px] h-12 lg:h-14 bg-[#D1DDD3] dark:bg-emerald-800/60 shrink-0 self-center"
              aria-hidden="true"
            />
          </div>

          {/* Project Title & Subtitle Header */}
          <div className="flex-1 min-w-0">
            <h1 className="font-serif font-bold text-xl sm:text-2xl lg:text-[28px] xl:text-[32px] text-[#133E26] dark:text-emerald-300 tracking-tight leading-[1.18] drop-shadow-xs">
              YieldVision: Machine Learning For Crop Yield Prediction
            </h1>
            <p className="font-sans text-xs sm:text-[13.5px] lg:text-[14.5px] text-[#4A5E51] dark:text-slate-200/90 font-medium leading-relaxed mt-1 sm:mt-1.5 max-w-4xl">
              Integrating Agronomic Field Trials, Soil Chemistry, Weather Telemetry and Oceanic Niño Climatic Stress
            </p>
          </div>
        </div>

        {/* Supporting Information Row: College, Guide, Students */}
        <div className="mt-5 sm:mt-6 pt-4 sm:pt-5 border-t border-[#E5EDE6]/80 dark:border-emerald-800/30 flex flex-wrap items-center gap-x-6 gap-y-4 lg:gap-x-8">
          {/* Section 1: College Name */}
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-9 h-9 sm:w-10 sm:h-10 rounded-xl bg-[#E8F3EB] dark:bg-emerald-950/70 border border-emerald-600/10 flex items-center justify-center text-[#245C3B] dark:text-emerald-400 shrink-0 shadow-xs">
              <GraduationCap className="w-5 h-5" />
            </div>
            <div className="min-w-0">
              <div className="text-[11px] sm:text-xs font-bold text-[#184E34] dark:text-emerald-400 uppercase tracking-wide">
                College Name:
              </div>
              <div className="text-xs sm:text-[13.5px] font-semibold text-[#273B2F] dark:text-slate-100 mt-0.5">
                KJ Somaiya Institute of Technology
              </div>
            </div>
          </div>

          {/* Subtle Vertical Divider between Section 1 & 2 */}
          <div 
            className="hidden xl:block w-px h-8 bg-[#D3E0D6] dark:bg-emerald-800/40 shrink-0 self-center" 
            aria-hidden="true" 
          />

          {/* Section 2: Guide Name */}
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-9 h-9 sm:w-10 sm:h-10 rounded-xl bg-[#E8F3EB] dark:bg-emerald-950/70 border border-emerald-600/10 flex items-center justify-center text-[#245C3B] dark:text-emerald-400 shrink-0 shadow-xs">
              <User className="w-5 h-5" />
            </div>
            <div className="min-w-0">
              <div className="text-[11px] sm:text-xs font-bold text-[#184E34] dark:text-emerald-400 uppercase tracking-wide">
                Guide Name:
              </div>
              <div className="text-xs sm:text-[13.5px] font-semibold text-[#273B2F] dark:text-slate-100 mt-0.5">
                Dr. Milind Nemade
              </div>
            </div>
          </div>

          {/* Subtle Vertical Divider between Section 2 & 3 */}
          <div 
            className="hidden xl:block w-px h-8 bg-[#D3E0D6] dark:bg-emerald-800/40 shrink-0 self-center" 
            aria-hidden="true" 
          />

          {/* Section 3: Students */}
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-9 h-9 sm:w-10 sm:h-10 rounded-xl bg-[#E8F3EB] dark:bg-emerald-950/70 border border-emerald-600/10 flex items-center justify-center text-[#245C3B] dark:text-emerald-400 shrink-0 shadow-xs">
              <Users className="w-5 h-5" />
            </div>
            <div className="min-w-0">
              <div className="text-[11px] sm:text-xs font-bold text-[#184E34] dark:text-emerald-400 uppercase tracking-wide">
                Students:
              </div>
              <div className="text-xs sm:text-[13.5px] font-semibold text-[#273B2F] dark:text-slate-100 mt-0.5">
                Karina Kesur &bull; Jenil Jani &bull; Yug Mavani
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

