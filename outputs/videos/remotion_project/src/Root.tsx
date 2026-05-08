import React from 'react';
import { Composition } from 'remotion';
import { CrowdWisdomAd } from './Composition';

// Path to voiceover - using forward slashes for cross-platform compatibility
const audioSrc = "./voiceover.mp3";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="CrowdWisdomAd"
        component={CrowdWisdomAd}
        durationInFrames={1800}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={{
          headline: "Stop Guessing. Start Winning.",
          cta: "Try Free for 7 Days",
          brandColor: "#00D4AA",
          audioSrc: audioSrc,
        }}
      />
    </>
  );
};
