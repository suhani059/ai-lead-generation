import React from 'react';

export const HeroIllustration: React.FC = () => {
  return (
    <div
      className="relative w-full max-w-[440px] mx-auto select-none"
      aria-hidden="true"
    >
      {/* Soft radial glow behind the 3D portal */}
      <div className="absolute inset-6 rounded-full bg-gradient-to-tr from-[#5b4cf5]/15 via-sky-300/20 to-amber-200/15 blur-2xl pointer-events-none" />

      <svg
        viewBox="0 0 460 390"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="w-full h-auto drop-shadow-[0_22px_34px_rgba(37,99,235,0.14)]"
      >
        <defs>
          <linearGradient id="deviceBody" x1="200" y1="30" x2="320" y2="330" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#9ec2ff" />
            <stop offset="55%" stopColor="#77a7fc" />
            <stop offset="100%" stopColor="#568ef2" />
          </linearGradient>
          <linearGradient id="deviceInner" x1="210" y1="44" x2="305" y2="320" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#b8d4ff" />
            <stop offset="100%" stopColor="#7eb0ff" />
          </linearGradient>
          <linearGradient id="searchPill" x1="150" y1="90" x2="360" y2="140" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#e2eeff" />
            <stop offset="100%" stopColor="#c9dffe" />
          </linearGradient>
          <linearGradient id="searchBtn" x1="150" y1="95" x2="195" y2="140" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#5d94f6" />
            <stop offset="100%" stopColor="#356ce0" />
          </linearGradient>
          <linearGradient id="globeGrad" x1="150" y1="240" x2="235" y2="335" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#659cf7" />
            <stop offset="100%" stopColor="#2d63d4" />
          </linearGradient>
          <linearGradient id="goldGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#ffd75e" />
            <stop offset="100%" stopColor="#f59e0b" />
          </linearGradient>
          <linearGradient id="chatGrad" x1="90" y1="165" x2="160" y2="230" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#5d93f7" />
            <stop offset="100%" stopColor="#3568d6" />
          </linearGradient>
          <linearGradient id="tealGrad" x1="315" y1="260" x2="395" y2="315" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#4fe3c1" />
            <stop offset="100%" stopColor="#14b8a6" />
          </linearGradient>
          <filter id="softClay" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="10" stdDeviation="8" floodColor="#1e3a8a" floodOpacity="0.16" />
          </filter>
        </defs>

        {/* Ground Shadow */}
        <ellipse cx="245" cy="346" rx="145" ry="14" fill="#cbd5e1" fillOpacity="0.55" />

        {/* Central Clay 3D Device / Dashboard Card */}
        <g filter="url(#softClay)">
          <rect x="180" y="34" width="150" height="296" rx="34" fill="#467be6" />
          <rect x="186" y="30" width="144" height="296" rx="32" fill="url(#deviceBody)" />
          <rect x="196" y="40" width="124" height="276" rx="24" fill="url(#deviceInner)" />
          {/* Top Notch / Dots */}
          <rect x="234" y="50" width="48" height="12" rx="6" fill="#4a80e8" fillOpacity="0.7" />
          <circle cx="244" cy="56" r="2.2" fill="#e0ecff" />
          <circle cx="253" cy="56" r="2.2" fill="#e0ecff" />
          <circle cx="262" cy="56" r="2.2" fill="#e0ecff" />
          <circle cx="271" cy="56" r="2.2" fill="#e0ecff" />
        </g>

        {/* Floating Evidence Document Stack (Right-Center) */}
        <g className="animate-float-medium" filter="url(#softClay)">
          <rect x="252" y="164" width="84" height="64" rx="12" transform="rotate(-7 252 164)" fill="#e2e8f0" />
          <rect x="256" y="159" width="84" height="64" rx="12" transform="rotate(-2 256 159)" fill="#ffffff" />
          <rect x="263" y="166" width="70" height="50" rx="8" fill="#dbeafe" />
          <path d="M266 212L284 191L299 205L313 189L330 212H266Z" fill="#38bdf8" />
          <circle cx="316" cy="179" r="6" fill="#fbbf24" />
        </g>

        {/* Confidence & Corroboration Bars Inside Portal */}
        <g className="animate-float-reverse">
          <rect x="232" y="236" width="66" height="10" rx="5" fill="#fbbf24" />
          <rect x="232" y="254" width="52" height="10" rx="5" fill="#34d399" />
          <rect x="232" y="272" width="60" height="10" rx="5" fill="#fb7185" />
        </g>

        {/* Floating Search Pill Overlapping Top */}
        <g className="animate-float-slow" filter="url(#softClay)">
          <rect x="132" y="88" width="232" height="48" rx="24" fill="#9bc0fa" />
          <rect x="136" y="84" width="228" height="48" rx="24" fill="url(#searchPill)" stroke="#ffffff" strokeWidth="2.5" />
          <rect x="188" y="96" width="154" height="24" rx="12" fill="#b4d0fb" fillOpacity="0.55" />
          {/* Glossy Search Icon Circle */}
          <circle cx="160" cy="108" r="20" fill="url(#searchBtn)" stroke="#ffffff" strokeWidth="2" />
          <circle cx="158" cy="106" r="7" stroke="#ffffff" strokeWidth="2.5" />
          <path d="M163 111L169 117" stroke="#ffffff" strokeWidth="2.5" strokeLinecap="round" />
        </g>

        {/* Animated Cursor Tapping Search */}
        <g className="animate-cursor-tap" filter="url(#softClay)">
          <path
            d="M170 120L198 136L185 140L181 153L170 120Z"
            fill="url(#goldGrad)"
            stroke="#fef3c7"
            strokeWidth="1.5"
            strokeLinejoin="round"
          />
        </g>

        {/* Floating Chat / Snippet Bubble (Left) */}
        <g className="animate-float-medium" filter="url(#softClay)">
          <circle cx="122" cy="196" r="29" fill="url(#chatGrad)" />
          <path d="M102 214L96 226L112 220" fill="#3568d6" />
          <rect x="108" y="185" width="28" height="4" rx="2" fill="#e0ecff" />
          <rect x="108" y="194" width="22" height="4" rx="2" fill="#e0ecff" />
          <rect x="108" y="203" width="25" height="4" rx="2" fill="#e0ecff" />
        </g>

        {/* Floating Verified Person Avatar Badge */}
        <g className="animate-float-reverse" filter="url(#softClay)">
          <circle cx="212" cy="196" r="22" fill="url(#goldGrad)" stroke="#fef9c3" strokeWidth="2" />
          <circle cx="212" cy="189" r="6.5" fill="#ffffff" />
          <path d="M199 208C199 201 204.8 197 212 197C219.2 197 225 201 225 208" fill="#ffffff" />
          <circle cx="228" cy="180" r="7" fill="#10b981" stroke="#ffffff" strokeWidth="1.8" />
          <path d="M225 180L227.2 182.2L231.2 178.2" stroke="#ffffff" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        </g>

        {/* Floating Globe + Magnifying Glass (Bottom Left) */}
        <g className="animate-float-slow" filter="url(#softClay)">
          <circle cx="188" cy="292" r="42" fill="url(#globeGrad)" />
          <ellipse cx="188" cy="292" rx="20" ry="42" stroke="#dbeafe" strokeWidth="2.5" fill="none" />
          <line x1="146" y1="292" x2="230" y2="292" stroke="#dbeafe" strokeWidth="2.5" />
          <path d="M153 272C168 278 208 278 223 272" stroke="#dbeafe" strokeWidth="2.2" fill="none" />
          <path d="M153 312C168 306 208 306 223 312" stroke="#dbeafe" strokeWidth="2.2" fill="none" />

          {/* Golden Magnifying Glass */}
          <circle cx="155" cy="272" r="22" fill="#ffffff" fillOpacity="0.25" stroke="url(#goldGrad)" strokeWidth="6" />
          <rect
            x="130"
            y="289"
            width="10"
            height="32"
            rx="5"
            transform="rotate(42 130 289)"
            fill="#60a5fa"
            stroke="#2563eb"
            strokeWidth="1.5"
          />
        </g>

        {/* Floating Email Verification Envelope (Right) */}
        <g className="animate-float-medium" filter="url(#softClay)">
          <rect x="336" y="180" width="70" height="50" rx="10" fill="url(#goldGrad)" />
          <path d="M341 185L371 207L401 185" stroke="#fef3c7" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" fill="none" />
          <circle cx="404" cy="181" r="9" fill="#f43f5e" stroke="#ffffff" strokeWidth="2" />
        </g>

        {/* Floating Verified Status Pill Bubble (Bottom Right) */}
        <g className="animate-float-reverse" filter="url(#softClay)">
          <rect x="322" y="256" width="66" height="44" rx="14" fill="url(#tealGrad)" />
          <path d="M332 296L326 308L343 300" fill="#14b8a6" />
          <circle cx="342" cy="278" r="3.2" fill="#ffffff" />
          <circle cx="355" cy="278" r="3.2" fill="#ffffff" />
          <circle cx="368" cy="278" r="3.2" fill="#ffffff" />
        </g>
      </svg>
    </div>
  );
};

export default HeroIllustration;
