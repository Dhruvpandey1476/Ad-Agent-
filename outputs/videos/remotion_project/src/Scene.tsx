import React from 'react';
import { AbsoluteFill, useCurrentFrame, interpolate } from 'remotion';

interface SceneProps {
  text: string;
  visualHint: string;
  startFrame: number;
  durationFrames: number;
  brandColor: string;
}

export const Scene: React.FC<SceneProps> = ({
  text,
  visualHint,
  startFrame,
  durationFrames,
  brandColor,
}) => {
  const frame = useCurrentFrame();
  
  // Scene visibility and fade
  const sceneOpacity = interpolate(
    frame,
    [startFrame, startFrame + 15, startFrame + durationFrames - 15, startFrame + durationFrames],
    [0, 1, 1, 0],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
  );

  return (
    <AbsoluteFill style={{ opacity: sceneOpacity, pointerEvents: 'none' }}>
      {/* Scene background */}
      <AbsoluteFill
        style={{
          background: `linear-gradient(135deg, rgba(10,10,10,0.9) 0%, rgba(0,0,0,0.8) 100%)`,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '40px',
        }}
      >
        {/* Visual hint text */}
        <div
          style={{
            fontSize: '18px',
            color: brandColor,
            marginBottom: '20px',
            textAlign: 'center',
            opacity: 0.7,
            fontStyle: 'italic',
          }}
        >
          {visualHint}
        </div>

        {/* Main scene text */}
        <div
          style={{
            fontSize: '32px',
            color: '#ffffff',
            textAlign: 'center',
            lineHeight: '1.4',
            maxWidth: '1800px',
            fontWeight: 500,
          }}
        >
          {text}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
