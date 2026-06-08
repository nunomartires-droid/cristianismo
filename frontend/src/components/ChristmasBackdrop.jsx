import React from "react";

/* Intense, layered Christmas backdrop — still readable and friendly.
   Layers (back→front): warm gradient sky, distant mountains, mid pine forest,
   foreground pines, gift boxes, candy canes, hanging lights with glow, twinkling stars. */
export default function ChristmasBackdrop({ bgUrl, lightsEnabled = true }) {
  return (
    <div className="absolute inset-0 -z-10 overflow-hidden pointer-events-none" aria-hidden>
      {bgUrl ? (
        <>
          <img src={bgUrl} alt="" className="absolute inset-0 w-full h-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-b from-white/65 via-white/45 to-white/75" />
        </>
      ) : (
        <>
          {/* Warm sky gradient with hint of dawn */}
          <div className="absolute inset-0" style={{
            background: "linear-gradient(180deg, #FDFBF7 0%, #FFE8D6 35%, #FFD6BA 60%, #E8D5C4 80%, #DDE5C9 100%)"
          }} />

          {/* Sun/moon glow */}
          <div className="absolute top-12 right-[14%] w-40 h-40 rounded-full opacity-70"
            style={{ background: "radial-gradient(circle, #FFD93D 0%, #FFB347 50%, transparent 75%)" }} />

          {/* Distant mountains */}
          <svg className="absolute bottom-[26%] left-0 w-full h-[24vh]" viewBox="0 0 1200 200" preserveAspectRatio="none">
            <path d="M0,200 L0,140 L120,80 L240,110 L360,60 L480,100 L600,50 L720,90 L840,40 L960,80 L1080,60 L1200,100 L1200,200 Z" fill="#A3B8A2" opacity="0.7"/>
            <path d="M0,200 L0,150 L80,120 L120,80 L160,120 L240,110 L240,200 Z M360,60 L320,120 L400,110 L360,60 Z M600,50 L560,110 L640,100 L600,50 Z M840,40 L800,100 L880,90 L840,40 Z" fill="#FFFFFF" opacity="0.6"/>
          </svg>

          {/* Mid pine layer */}
          <svg className="absolute bottom-[18%] left-0 w-full h-[24vh]" viewBox="0 0 1200 200" preserveAspectRatio="none">
            {[60,160,260,360,460,560,660,760,860,960,1060,1140].map((x,i) => (
              <g key={i}>
                <polygon points={`${x},${110+(i%3)*10} ${x-30},${190} ${x+30},${190}`} fill="#52796F" opacity="0.55"/>
                <polygon points={`${x},${130+(i%3)*10} ${x-22},${190} ${x+22},${190}`} fill="#354F52" opacity="0.6"/>
              </g>
            ))}
          </svg>

          {/* Foreground pines (chunky) with snow caps */}
          <svg className="absolute bottom-0 left-0 w-full h-[26vh]" viewBox="0 0 1200 260" preserveAspectRatio="none">
            <defs>
              <linearGradient id="pineGrad" x1="0" x2="0" y1="0" y2="1">
                <stop offset="0%" stopColor="#2D6A4F"/>
                <stop offset="100%" stopColor="#1B4332"/>
              </linearGradient>
            </defs>
            {/* Big pines */}
            {[80, 280, 520, 760, 1000, 1180].map((x,i) => (
              <g key={i}>
                <polygon points={`${x},${30+(i%2)*20} ${x-70},${130} ${x-50},${130} ${x-90},${200} ${x-65},${200} ${x-110},${260} ${x+110},${260} ${x+65},${200} ${x+90},${200} ${x+50},${130} ${x+70},${130}`} fill="url(#pineGrad)"/>
                {/* Snow caps */}
                <polygon points={`${x},${30+(i%2)*20} ${x-15},${55+(i%2)*20} ${x+15},${55+(i%2)*20}`} fill="#FFFFFF"/>
                {/* Trunk */}
                <rect x={x-8} y="250" width="16" height="10" fill="#5C4033"/>
                {/* Ornaments */}
                <circle cx={x-30} cy="170" r="7" fill="#FF6B6B"/>
                <circle cx={x+25} cy="195" r="6" fill="#FFD93D"/>
                <circle cx={x-15} cy="130" r="5" fill="#FFFFFF"/>
                <circle cx={x+40} cy="225" r="7" fill="#005F73"/>
                {/* Star top */}
                <polygon points={`${x},${10+(i%2)*20} ${x-6},${28+(i%2)*20} ${x+6},${28+(i%2)*20}`} fill="#FFD93D"/>
              </g>
            ))}
          </svg>

          {/* Gift boxes on the ground */}
          <svg className="absolute bottom-0 left-0 w-full h-[10vh]" viewBox="0 0 1200 80" preserveAspectRatio="none">
            {[180, 420, 680, 920].map((x,i) => {
              const colors = [["#FF6B6B","#FFD93D"], ["#005F73","#FFD93D"], ["#2D6A4F","#FF6B6B"], ["#FFD93D","#FF6B6B"]];
              const [body, ribbon] = colors[i];
              return (
                <g key={i}>
                  <rect x={x-25} y="40" width="50" height="40" fill={body} rx="3"/>
                  <rect x={x-4} y="40" width="8" height="40" fill={ribbon}/>
                  <rect x={x-25} y="56" width="50" height="6" fill={ribbon}/>
                  {/* Bow */}
                  <circle cx={x-6} cy="38" r="6" fill={ribbon}/>
                  <circle cx={x+6} cy="38" r="6" fill={ribbon}/>
                </g>
              );
            })}
          </svg>

          {/* Candy canes hanging on top corners */}
          <svg className="absolute top-2 left-4 h-28 w-14" viewBox="0 0 60 120">
            <path d="M30 10 Q30 0 40 0 Q50 0 50 10 L50 90" stroke="#FF6B6B" strokeWidth="10" fill="none" strokeLinecap="round"/>
            <path d="M30 10 Q30 0 40 0 Q50 0 50 10 L50 90" stroke="#FFFFFF" strokeWidth="6" fill="none" strokeLinecap="round" strokeDasharray="8 8"/>
          </svg>
          <svg className="absolute top-2 right-4 h-28 w-14" viewBox="0 0 60 120" style={{transform: "scaleX(-1)"}}>
            <path d="M30 10 Q30 0 40 0 Q50 0 50 10 L50 90" stroke="#FF6B6B" strokeWidth="10" fill="none" strokeLinecap="round"/>
            <path d="M30 10 Q30 0 40 0 Q50 0 50 10 L50 90" stroke="#FFFFFF" strokeWidth="6" fill="none" strokeLinecap="round" strokeDasharray="8 8"/>
          </svg>

          {/* Hanging string of lights */}
          {lightsEnabled && (
            <svg className="absolute top-0 left-0 w-full h-32" viewBox="0 0 1200 130" preserveAspectRatio="none">
              <path d="M0,5 Q300,80 600,15 T1200,30" stroke="#0B1D3A" strokeWidth="1.5" fill="none" opacity="0.5"/>
              {[60, 140, 220, 300, 380, 460, 540, 620, 700, 780, 860, 940, 1020, 1100, 1170].map((x,i) => {
                const colors = ["#FF6B6B","#FFD93D","#005F73","#2D6A4F","#FF8C42"];
                const c = colors[i % colors.length];
                const y = 5 + 75 * Math.sin((x/1200) * Math.PI) + (i%2 ? 4 : 0);
                return (
                  <g key={i}>
                    <line x1={x} y1={y-12} x2={x} y2={y-4} stroke="#0B1D3A" strokeWidth="1.2" opacity="0.6"/>
                    <ellipse cx={x} cy={y+2} rx="6" ry="9" fill={c}/>
                    <ellipse cx={x} cy={y+2} rx="9" ry="12" fill={c} opacity="0.35" style={{animation:`float-light ${2+(i%4)}s ease-in-out ${(i*0.2)}s infinite`}}/>
                    <ellipse cx={x-2} cy={y-1} rx="2" ry="3" fill="#FFFFFF" opacity="0.7"/>
                  </g>
                );
              })}
            </svg>
          )}

          {/* Twinkle stars across the sky */}
          {Array.from({ length: 22 }).map((_, i) => (
            <span
              key={i}
              className="absolute"
              style={{
                top: `${(i * 41) % 55}%`,
                left: `${(i * 73) % 96}%`,
                width: 4 + (i % 4) * 2,
                height: 4 + (i % 4) * 2,
                background: "#FFD93D",
                borderRadius: "9999px",
                boxShadow: "0 0 8px #FFD93D",
                opacity: 0.7,
                animation: `float-light ${3 + (i % 5)}s ease-in-out ${(i * 0.25)}s infinite`,
              }}
            />
          ))}
        </>
      )}
    </div>
  );
}
