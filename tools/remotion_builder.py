"""
tools/remotion_builder.py

CrewAI-compatible tool that generates a complete Remotion project
(index.tsx + composition) for a 60-second ad with subtitles.
Remotion renders programmatic React videos – no proprietary API needed.
"""
from __future__ import annotations

import json
import textwrap
from pathlib import Path
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from config import settings
from utils import get_logger, save_json

logger = get_logger("remotion_builder")

# Total frames at 30fps for 60 seconds
TOTAL_FRAMES = 1800
FPS = 30


class RemotionInput(BaseModel):
    script_text: str = Field(description="Full 60-second ad script with scene breaks")
    audio_path: str = Field(description="Path to the ElevenLabs voiceover MP3")
    headline: str = Field(description="Main headline for the ad")
    cta: str = Field(default="Try CrowdWisdomTrading Free", description="Call-to-action text")
    brand_color: str = Field(default="#00D4AA", description="Primary brand color (hex)")


class RemotionBuilderTool(BaseTool):
    name: str = "remotion_builder"
    description: str = (
        "Generates a complete Remotion React video project for a 60-second ad. "
        "Outputs TypeScript source files and a render command. "
        "Includes animated subtitles, scene transitions, and voiceover sync."
    )
    args_schema: Type[BaseModel] = RemotionInput

    def _run(
        self,
        script_text: str,
        audio_path: str,
        headline: str,
        cta: str = "Try CrowdWisdomTrading Free",
        brand_color: str = "#00D4AA",
    ) -> str:
        logger.info("[cyan]RemotionBuilderTool[/] generating video project …")

        video_dir = settings.VIDEOS_DIR / "remotion_project"
        video_dir.mkdir(parents=True, exist_ok=True)
        src_dir = video_dir / "src"
        src_dir.mkdir(exist_ok=True)

        # Parse script into scenes
        scenes = self._parse_scenes(script_text)

        # Generate files
        files_created = []

        pkg = self._package_json(video_dir)
        (video_dir / "package.json").write_text(pkg)
        files_created.append("package.json")

        root_tsx = self._root_tsx(scenes, headline, cta, brand_color, audio_path)
        (src_dir / "Root.tsx").write_text(root_tsx)
        files_created.append("src/Root.tsx")

        composition_tsx = self._composition_tsx(scenes, brand_color)
        (src_dir / "Composition.tsx").write_text(composition_tsx)
        files_created.append("src/Composition.tsx")

        subtitle_tsx = self._subtitle_component()
        (src_dir / "Subtitle.tsx").write_text(subtitle_tsx)
        files_created.append("src/Subtitle.tsx")

        scene_tsx = self._scene_component(brand_color)
        (src_dir / "Scene.tsx").write_text(scene_tsx)
        files_created.append("src/Scene.tsx")

        index_ts = "export { RemotionRoot } from './Root';\n"
        (src_dir / "index.ts").write_text(index_ts)
        files_created.append("src/index.ts")

        tsconfig = self._tsconfig()
        (video_dir / "tsconfig.json").write_text(tsconfig)
        files_created.append("tsconfig.json")

        # Save scenes manifest for reference
        scenes_path = video_dir / "scenes.json"
        save_json(scenes, scenes_path)
        files_created.append("scenes.json")

        readme = self._readme(video_dir, audio_path)
        (video_dir / "README.md").write_text(readme)
        files_created.append("README.md")

        result = {
            "status": "success",
            "project_dir": str(video_dir),
            "files_created": files_created,
            "scenes_count": len(scenes),
            "total_duration_seconds": 60,
            "render_command": (
                f"cd {video_dir} && npm install && "
                "npx remotion render src/index.ts CrowdWisdomAd out/ad.mp4"
            ),
            "preview_command": f"cd {video_dir} && npx remotion preview src/index.ts",
        }

        logger.info(f"[green]✓ Remotion project created at[/] {video_dir}")
        logger.info(f"  Files: {', '.join(files_created)}")
        return json.dumps(result, indent=2)

    # ── Scene parser ────────────────────────────────────────────────

    @staticmethod
    def _parse_scenes(script: str) -> list[dict]:
        """
        Split script on double newlines or [SCENE] markers.
        Each scene gets proportional frame allocation across 1800 total frames.
        """
        import re
        # Support [SCENE X] or double-newline breaks
        parts = re.split(r"\[SCENE\s*\d+\]|\n\n+", script.strip())
        parts = [p.strip() for p in parts if p.strip()]

        if not parts:
            parts = [script]

        frames_each = TOTAL_FRAMES // len(parts)
        remainder = TOTAL_FRAMES - frames_each * len(parts)

        scenes = []
        start = 0
        for i, text in enumerate(parts):
            duration = frames_each + (1 if i < remainder else 0)
            # Extract optional visual direction in parentheses
            import re as _re
            visual_match = _re.search(r"\(([^)]+)\)", text)
            visual_hint = visual_match.group(1) if visual_match else f"Scene {i+1}"
            clean_text = _re.sub(r"\([^)]+\)", "", text).strip()

            scenes.append({
                "id": i,
                "text": clean_text,
                "visual_hint": visual_hint,
                "start_frame": start,
                "duration_frames": duration,
                "start_seconds": round(start / FPS, 2),
                "duration_seconds": round(duration / FPS, 2),
            })
            start += duration

        return scenes

    # ── File generators ────────────────────────────────────────────

    @staticmethod
    def _package_json(project_dir: Path) -> str:
        return json.dumps({
            "name": "crowdwisdom-ad",
            "version": "1.0.0",
            "description": "CrowdWisdomTrading 60-second ad generated by AI agent",
            "scripts": {
                "start": "remotion preview src/index.ts",
                "build": "remotion render src/index.ts CrowdWisdomAd out/ad.mp4",
                "render": "remotion render src/index.ts CrowdWisdomAd out/ad.mp4 --codec=h264"
            },
            "dependencies": {
                "remotion": "^4.0.0",
                "@remotion/player": "^4.0.0",
                "react": "^18.0.0",
                "react-dom": "^18.0.0"
            },
            "devDependencies": {
                "@types/react": "^18.0.0",
                "typescript": "^5.0.0"
            }
        }, indent=2)

    @staticmethod
    def _root_tsx(scenes: list[dict], headline: str, cta: str, brand_color: str, audio_path: str) -> str:
        audio_import = (
            f'const audioSrc = "{audio_path}";'
            if audio_path
            else 'const audioSrc = null; // Add ElevenLabs MP3 path here'
        )
        return textwrap.dedent(f"""\
            import {{ Composition, registerRoot }} from 'remotion';
            import {{ CrowdWisdomAd }} from './Composition';

            {audio_import}

            export const RemotionRoot: React.FC = () => {{
              return (
                <>
                  <Composition
                    id="CrowdWisdomAd"
                    component={{CrowdWisdomAd}}
                    durationInFrames={{{TOTAL_FRAMES}}}
                    fps={{{FPS}}}
                    width={{1080}}
                    height={{1920}}
                    defaultProps={{{{
                      headline: {json.dumps(headline)},
                      cta: {json.dumps(cta)},
                      brandColor: {json.dumps(brand_color)},
                      audioSrc: audioSrc,
                    }}}}
                  />
                </>
              );
            }};

            registerRoot(RemotionRoot);
        """)

    @staticmethod
    def _composition_tsx(scenes: list[dict], brand_color: str) -> str:
        scenes_json = json.dumps(scenes, indent=6)
        return textwrap.dedent(f"""\
            import React from 'react';
            import {{
              AbsoluteFill,
              Audio,
              Sequence,
              useCurrentFrame,
              useVideoConfig,
              interpolate,
              spring,
            }} from 'remotion';
            import {{ Scene }} from './Scene';
            import {{ Subtitle }} from './Subtitle';

            interface Props {{
              headline: string;
              cta: string;
              brandColor: string;
              audioSrc: string | null;
            }}

            const SCENES = {scenes_json};

            export const CrowdWisdomAd: React.FC<Props> = ({{
              headline,
              cta,
              brandColor,
              audioSrc,
            }}) => {{
              const frame = useCurrentFrame();
              const {{ fps }} = useVideoConfig();

              // Fade-in for entire video
              const opacity = interpolate(frame, [0, 15], [0, 1], {{
                extrapolateRight: 'clamp',
              }});

              return (
                <AbsoluteFill style={{{{ opacity }}}}>
                  {{/* Background gradient */}}
                  <AbsoluteFill
                    style={{{{
                      background: `linear-gradient(160deg, #0a0a0a 0%, #111827 50%, ${{brandColor}}22 100%)`,
                    }}}}
                  />

                  {{/* Voiceover audio */}}
                  {{audioSrc && (
                    <Audio src={{audioSrc}} />
                  )}}

                  {{/* Scenes */}}
                  {{SCENES.map((scene) => (
                    <Sequence
                      key={{scene.id}}
                      from={{scene.start_frame}}
                      durationInFrames={{scene.duration_frames}}
                    >
                      <Scene
                        text={{scene.text}}
                        visualHint={{scene.visual_hint}}
                        brandColor={{brandColor}}
                        isFirst={{scene.id === 0}}
                        isLast={{scene.id === SCENES.length - 1}}
                        cta={{cta}}
                        headline={{headline}}
                      />
                      <Subtitle text={{scene.text}} brandColor={{brandColor}} />
                    </Sequence>
                  ))}}
                </AbsoluteFill>
              );
            }};
        """)

    @staticmethod
    def _scene_component(brand_color: str) -> str:
        return textwrap.dedent("""\
            import React from 'react';
            import {
              AbsoluteFill,
              useCurrentFrame,
              interpolate,
              spring,
              useVideoConfig,
            } from 'remotion';

            interface SceneProps {
              text: string;
              visualHint: string;
              brandColor: string;
              isFirst: boolean;
              isLast: boolean;
              cta: string;
              headline: string;
            }

            export const Scene: React.FC<SceneProps> = ({
              text, visualHint, brandColor, isFirst, isLast, cta, headline,
            }) => {
              const frame = useCurrentFrame();
              const { fps } = useVideoConfig();

              const slideIn = spring({ frame, fps, config: { damping: 14 } });
              const translateY = interpolate(slideIn, [0, 1], [60, 0]);
              const opacity = interpolate(frame, [0, 12], [0, 1], { extrapolateRight: 'clamp' });

              return (
                <AbsoluteFill
                  style={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'center',
                    padding: '60px 40px',
                  }}
                >
                  {isFirst && (
                    <div style={{
                      color: brandColor,
                      fontSize: 28,
                      fontFamily: 'system-ui, sans-serif',
                      fontWeight: 700,
                      letterSpacing: '0.15em',
                      textTransform: 'uppercase',
                      marginBottom: 24,
                      opacity,
                    }}>
                      CrowdWisdomTrading
                    </div>
                  )}

                  <div style={{
                    color: '#ffffff',
                    fontSize: isFirst ? 52 : 44,
                    fontFamily: 'system-ui, sans-serif',
                    fontWeight: 800,
                    textAlign: 'center',
                    lineHeight: 1.2,
                    transform: `translateY(${translateY}px)`,
                    opacity,
                    maxWidth: 900,
                    textShadow: '0 2px 20px rgba(0,0,0,0.8)',
                  }}>
                    {isFirst ? headline : text}
                  </div>

                  {/* Visual hint label */}
                  <div style={{
                    marginTop: 20,
                    color: '#ffffff66',
                    fontSize: 18,
                    fontFamily: 'monospace',
                    opacity: interpolate(frame, [8, 20], [0, 0.6], { extrapolateRight: 'clamp' }),
                  }}>
                    {visualHint}
                  </div>

                  {/* CTA on last scene */}
                  {isLast && (
                    <div style={{
                      marginTop: 48,
                      background: brandColor,
                      color: '#000',
                      padding: '18px 48px',
                      borderRadius: 50,
                      fontSize: 26,
                      fontWeight: 800,
                      fontFamily: 'system-ui, sans-serif',
                      opacity: interpolate(frame, [10, 25], [0, 1], { extrapolateRight: 'clamp' }),
                      transform: `scale(${interpolate(frame, [10, 25], [0.8, 1], { extrapolateRight: 'clamp' })})`,
                    }}>
                      {cta}
                    </div>
                  )}
                </AbsoluteFill>
              );
            };
        """)

    @staticmethod
    def _subtitle_component() -> str:
        return textwrap.dedent("""\
            import React from 'react';
            import {
              AbsoluteFill,
              useCurrentFrame,
              interpolate,
            } from 'remotion';

            interface SubtitleProps {
              text: string;
              brandColor: string;
            }

            export const Subtitle: React.FC<SubtitleProps> = ({ text, brandColor }) => {
              const frame = useCurrentFrame();
              // Subtitles appear after 5 frames and fade out 10 frames before scene end
              const opacity = interpolate(frame, [5, 15], [0, 1], { extrapolateRight: 'clamp' });

              // Split text into ≤6 word chunks for subtitle display
              const words = text.split(' ');
              const chunks: string[] = [];
              for (let i = 0; i < words.length; i += 6) {
                chunks.push(words.slice(i, i + 6).join(' '));
              }
              // Show one chunk at a time based on frame
              const chunkIndex = Math.floor(frame / 30) % chunks.length;
              const currentChunk = chunks[chunkIndex] || '';

              return (
                <AbsoluteFill
                  style={{
                    display: 'flex',
                    alignItems: 'flex-end',
                    justifyContent: 'center',
                    paddingBottom: 120,
                  }}
                >
                  <div
                    style={{
                      background: 'rgba(0,0,0,0.75)',
                      borderLeft: `4px solid ${brandColor}`,
                      color: '#fff',
                      fontSize: 32,
                      fontFamily: 'system-ui, sans-serif',
                      fontWeight: 600,
                      padding: '12px 24px',
                      borderRadius: '0 8px 8px 0',
                      maxWidth: '90%',
                      textAlign: 'center',
                      opacity,
                    }}
                  >
                    {currentChunk}
                  </div>
                </AbsoluteFill>
              );
            };
        """)

    @staticmethod
    def _tsconfig() -> str:
        return json.dumps({
            "compilerOptions": {
                "target": "ES2020",
                "module": "CommonJS",
                "lib": ["ES2020", "DOM"],
                "jsx": "react",
                "strict": True,
                "esModuleInterop": True,
                "skipLibCheck": True,
                "outDir": "./dist"
            },
            "include": ["src/**/*"],
            "exclude": ["node_modules"]
        }, indent=2)

    @staticmethod
    def _readme(project_dir: Path, audio_path: str) -> str:
        return textwrap.dedent(f"""\
            # CrowdWisdomTrading – Remotion Ad Project

            Generated automatically by the CrowdWisdomTrading Ad AI Agent.

            ## Quick Start

            ```bash
            # 1. Install dependencies
            npm install

            # 2. Preview in browser (hot reload)
            npm start

            # 3. Render final MP4
            npm run render
            # Output: out/ad.mp4
            ```

            ## Audio
            Voiceover: `{audio_path}`
            Generated by ElevenLabs TTS.

            ## Project structure
            ```
            src/
              Root.tsx        – Remotion root, registers composition
              Composition.tsx – Main 60s ad composition with scene sequencing
              Scene.tsx       – Individual scene component with animations
              Subtitle.tsx    – Animated subtitle overlay
            scenes.json       – Scene timing manifest
            ```

            ## Customization
            - Edit `scenes.json` to adjust timing
            - Edit `Composition.tsx` `defaultProps` to change headline/CTA/color
            - Drop in a background video to `public/bg.mp4` and reference in `Scene.tsx`
        """)
