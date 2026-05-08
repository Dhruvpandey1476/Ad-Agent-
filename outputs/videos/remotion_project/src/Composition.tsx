            import React from 'react';
            import {
              AbsoluteFill,
              Audio,
              useCurrentFrame,
              interpolate,
            } from 'remotion';

            interface Props {
              headline: string;
              cta: string;
              brandColor: string;
              audioSrc: string | null;
            }

            const SCENES = [
      {
            "id": 0,
            "text": "Are you watching the market while you should be living your life?",
            "visual_hint": "Close-up of stressed person checking phone",
            "start_frame": 0,
            "duration_frames": 300,
            "start_seconds": 0.0,
            "duration_seconds": 10.0
      },
      {
            "id": 1,
            "text": "Most retail investors lose money not because the market is rigged, but because they're trading alone. Without a signal. Without a community.",
            "visual_hint": "Montage of red portfolio screens",
            "start_frame": 300,
            "duration_frames": 300,
            "start_seconds": 10.0,
            "duration_seconds": 10.0
      },
      {
            "id": 2,
            "text": "CrowdWisdomTrading changes that. Real-time alerts from 50,000 verified traders, sent straight to your phone.",
            "visual_hint": "App notification appearing on phone",
            "start_frame": 600,
            "duration_frames": 300,
            "start_seconds": 20.0,
            "duration_seconds": 10.0
      },
      {
            "id": 3,
            "text": "Our members averaged 23% ROI last year. That's not luck. That's the crowd working for you.",
            "visual_hint": "Testimonial text overlay, green portfolio chart",
            "start_frame": 900,
            "duration_frames": 300,
            "start_seconds": 30.0,
            "duration_seconds": 10.0
      },
      {
            "id": 4,
            "text": "Imagine getting a trade alert, acting on it in 30 seconds, and watching your portfolio grow while you get on with your day.",
            "visual_hint": "Person relaxed at coffee shop, glancing at phone",
            "start_frame": 1200,
            "duration_frames": 300,
            "start_seconds": 40.0,
            "duration_seconds": 10.0
      },
      {
            "id": 5,
            "text": "Start your free 7-day trial now. No credit card required. Join the crowd that's already winning.",
            "visual_hint": "Logo and CTA button",
            "start_frame": 1500,
            "duration_frames": 300,
            "start_seconds": 50.0,
            "duration_seconds": 10.0
      }
];

            export const CrowdWisdomAd: React.FC<Props> = ({
              headline,
              cta,
              brandColor,
              audioSrc,
            }) => {
              const frame = useCurrentFrame();

              const opacity = interpolate(frame, [0, 15, 1785, 1800], [0, 1, 1, 0], {
                extrapolateRight: 'clamp',
              });

              const sceneIndex = Math.floor(frame / 300);
              const sceneFrame = frame % 300;
              
              const sceneTexts = [
                "Are you watching the market while you should be living your life?",
                "Most retail investors lose money not because the market is rigged, but because they're trading alone.",
                "CrowdWisdomTrading changes that. Real-time alerts from 50,000 verified traders.",
                "App notification sent straight to your phone.",
                "Join winners. Stop losing money alone.",
                headline
              ];

              const currentText = sceneTexts[Math.min(sceneIndex, sceneTexts.length - 1)];

              return (
                <AbsoluteFill style={{ opacity }}>
                  <AbsoluteFill
                    style={{
                      background: `linear-gradient(160deg, #0a0a0a 0%, #111827 50%, ${brandColor}22 100%)`,
                    }}
                  />

                  {/* Skip audio for now - no voiceover file */}
                  {/* audioSrc && (
                    <Audio src={audioSrc} />
                  ) */}

                  <AbsoluteFill
                    style={{
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      justifyContent: 'center',
                      padding: '40px',
                    }}
                  >
                    <div
                      style={{
                        fontSize: '48px',
                        color: '#ffffff',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        maxWidth: '1600px',
                        lineHeight: '1.4',
                      }}
                    >
                      {currentText}
                    </div>
                    <div
                      style={{
                        fontSize: '32px',
                        color: brandColor,
                        marginTop: '60px',
                      }}
                    >
                      {cta}
                    </div>
                  </AbsoluteFill>
                </AbsoluteFill>
              );
            };
