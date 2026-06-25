#!/usr/bin/env python3
"""
Batch TMDB Movie Embed Resolver
Processes all TMDB IDs from tmdb movis ids.txt using the multiembed resolver.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

def load_tmdb_ids():
    """Load TMDB IDs from the text file."""
    ids_file = Path("/home/workdir/attachments/tmdb movis ids.txt")
    if not ids_file.exists():
        print(f"Error: {ids_file} not found!")
        sys.exit(1)
    
    with open(ids_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    tmdb_ids = []
    for line in lines:
        line = line.strip()
        if line and line.isdigit():
            tmdb_ids.append(int(line))
    
    print(f"Loaded {len(tmdb_ids)} TMDB IDs")
    return tmdb_ids

def resolve_single(tmdb_id):
    """Resolve one TMDB ID using the original embed_resolver.py"""
    url = f"https://multiembed.mov/?video_id={tmdb_id}&tmdb=1"
    resolver_script = Path("/home/workdir/mutliembed_video-main/embed_resolver.py")
    
    try:
        result = subprocess.run(
            [sys.executable, str(resolver_script), url],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            try:
                data = json.loads(result.stdout)
                return {
                    "tmdb_id": tmdb_id,
                    "url": url,
                    "success": data.get("ok", False),
                    "sources": data.get("sources", []),
                    "proxy_used": data.get("proxy_used", ""),
                    "errors": data.get("errors", []),
                    "status": data.get("status", "unknown")
                }
            except json.JSONDecodeError:
                return {
                    "tmdb_id": tmdb_id,
                    "url": url,
                    "success": False,
                    "error": "Failed to parse JSON output",
                    "raw_output": result.stdout[:500]
                }
        else:
            return {
                "tmdb_id": tmdb_id,
                "url": url,
                "success": False,
                "error": f"Process failed with code {result.returncode}",
                "stderr": result.stderr[:500]
            }
            
    except subprocess.TimeoutExpired:
        return {
            "tmdb_id": tmdb_id,
            "url": url,
            "success": False,
            "error": "Timeout"
        }
    except Exception as e:
        return {
            "tmdb_id": tmdb_id,
            "url": url,
            "success": False,
            "error": str(e)
        }

def main():
    print("=== MultiEmbed Batch Resolver ===")
    
    tmdb_ids = load_tmdb_ids()
    results = []
    success_count = 0
    
    for i, tid in enumerate(tmdb_ids, 1):
        print(f"[{i:3d}/{len(tmdb_ids)}] Processing TMDB ID: {tid}")
        result = resolve_single(tid)
        results.append(result)
        
        if result.get("success"):
            success_count += 1
            src_count = len(result.get("sources", []))
            print(f"  ✅ Success: {src_count} sources")
        else:
            print(f"  ❌ Failed: {result.get('error', result.get('status', 'unknown'))}")
        
        # Small delay to be nice to proxies
        if i % 5 == 0:
            print("  [Pausing 2s...] ")
            import time
            time.sleep(2)
    
    # Save results
    output_file = Path("/home/workdir/all_resolves.json")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump({
            "total": len(tmdb_ids),
            "successful": success_count,
            "failed": len(tmdb_ids) - success_count,
            "results": results
        }, f, indent=2, ensure_ascii=False)
    
    print("\n" + "="*60)
    print(f"Batch complete! {success_count}/{len(tmdb_ids)} successful")
    print(f"Full report saved to: {output_file}")
    print("="*60)

if __name__ == "__main__":
    main()
