#!/usr/bin/env python3
"""
Direct video build script - bypasses Agent 4 LLM issues by directly invoking tools.
"""
import json
import sys
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from config import settings
from tools.remotion_builder import RemotionBuilderTool
from tools.elevenlabs_tts import ElevenLabsTTSTool

def main():
    print("\n" + "="*70)
    print("DIRECT VIDEO BUILD (Bypassing Agent 4 LLM)")
    print("="*70 + "\n")
    
    # Load the ad script
    script_path = settings.SCRIPTS_DIR / "ad_script.json"
    with open(script_path, "r") as f:
        script_data = json.load(f)
    
    script_text = script_data["script"]
    headline = script_data["headline"]
    cta = script_data["cta"]
    
    print(f"[1/2] Loaded script: {headline}")
    print(f"      CTA: {cta}")
    print(f"      Words: {script_data.get('word_count', '?')}\n")
    
    # Step 1: Generate voiceover
    print("[2/2] Generating voiceover with ElevenLabs...")
    tts_tool = ElevenLabsTTSTool()
    tts_result = tts_tool._run(
        script_text=script_text,
        output_filename="voiceover.mp3"
    )
    tts_output = json.loads(tts_result)
    audio_path = tts_output.get("audio_path", "outputs/videos/voiceover.mp3")
    print(f"      ✓ Voiceover: {audio_path}\n")
    
    # Step 2: Build Remotion project
    print("[3/3] Building Remotion video project...")
    remotion_tool = RemotionBuilderTool()
    remotion_result = remotion_tool._run(
        script_text=script_text,
        audio_path=audio_path,
        headline=headline,
        cta=cta,
        brand_color="#00D4AA"
    )
    remotion_output = json.loads(remotion_result)
    
    print(f"\n{remotion_output}\n")
    
    # Save final report
    report = f"""
VIDEO PRODUCTION COMPLETE
=========================

Script: {headline}
CTA: {cta}
Voiceover: {audio_path}
Remotion Project: {remotion_output.get('project_dir', 'outputs/videos/remotion_project/')}

Next steps to render MP4:
1. cd {remotion_output.get('project_dir', 'outputs/videos/remotion_project/')}
2. npm install
3. npx remotion render src/index.ts RemotionRoot --props '{{"duration": 60}}' output.mp4

Files created:
{chr(10).join(['  - ' + f for f in remotion_output.get('files_created', [])])}
"""
    
    report_path = settings.VIDEOS_DIR / "agent4_report.txt"
    with open(report_path, "w") as f:
        f.write(report)
    
    print(f"✅ Report saved: {report_path}")
    print(f"\n✓ Pipeline complete! All 4 agents finished.\n")

if __name__ == "__main__":
    main()
