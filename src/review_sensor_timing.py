#!/usr/bin/env python3
"""Summarize saved scalar sensor metadata without identifying sound content."""
import argparse
import json
from pathlib import Path

from benchmark_live import distribution


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    args = parser.parse_args()
    directory = Path(args.directory)
    rows = [json.loads(line) for line in (directory / 'metadata.jsonl').read_text().splitlines()]
    audio = [row for row in rows if row['kind'] == 'audio']
    timing = [row for row in rows if row['kind'] == 'timing']
    vision = [row for row in rows if row['kind'] == 'vision']
    if min(len(audio), len(timing), len(vision)) < 2:
        raise ValueError('Need at least two observations of each stream')
    groups = []
    for row in audio:
        if row['active']:
            if not groups or row['received_monotonic']-groups[-1][-1]['received_monotonic'] > .8:
                groups.append([])
            groups[-1].append(row)
    deltas = [row['delta_ms'] for row in timing if row['delta_ms'] is not None]
    aligned = [row for row in timing if row['aligned']]
    summary = dict(
        counts=dict(audio=len(audio), timing=len(timing), vision=len(vision)),
        audio_sequence_first=audio[0]['sequence'], audio_sequence_last=audio[-1]['sequence'],
        audio_missing_sequences=sum(max(0, b['sequence']-a['sequence']-1)
                                    for a, b in zip(audio, audio[1:])),
        audio_out_of_order=sum(b['sequence'] <= a['sequence'] for a, b in zip(audio, audio[1:])),
        audio_observed_rate_hz=(len(audio)-1)/(audio[-1]['received_monotonic']-audio[0]['received_monotonic']),
        audio_receipt_gap_seconds=distribution([b['received_monotonic']-a['received_monotonic']
                                               for a, b in zip(audio, audio[1:])]),
        rms=distribution([row['rms'] for row in audio]),
        clipping_blocks=sum(row['clipped_fraction'] > 0 for row in audio),
        peak_clipped_fraction=max(row['clipped_fraction'] for row in audio),
        active_blocks=sum(row['active'] for row in audio),
        high_level_groups=[dict(start=g[0]['received_utc'], end=g[-1]['received_utc'],
                                blocks=len(g), peak_rms=max(row['rms'] for row in g)) for g in groups],
        aligned_count=len(aligned), aligned_fraction=len(aligned)/len(timing),
        signed_receipt_delta_ms=distribution(deltas),
        absolute_receipt_delta_ms=distribution([abs(value) for value in deltas]),
        vision_stale=sum(row['status'] != 'LIVE' for row in vision),
        vision_alerts_first=vision[0]['alert_count'], vision_alerts_last=vision[-1]['alert_count'],
        all_recording_flags_false=all(row['recording'] is False for row in audio+timing),
        interpretation='Receipt-time comparison only; high-level groups do not classify claps or establish hardware synchronization.')
    marker_path = directory / 'markers.jsonl'
    if marker_path.exists():
        markers = [json.loads(line) for line in marker_path.read_text().splitlines()]
        start = next((m['received_monotonic'] for m in markers
                      if m['label'] == 'quiet_baseline_instruction'), None)
        end = next((m['received_monotonic'] for m in markers
                    if m['label'] == 'operator_confirmed_three_claps_completed'), None)
        if start is not None and end is not None:
            baseline = [r for r in audio if start <= r['received_monotonic'] <= start+10]
            controlled = [g for g in groups if start <= g[0]['received_monotonic'] <= end]
            summary['operator_controlled_window'] = dict(
                baseline_first_10s_rms=distribution([r['rms'] for r in baseline]) if baseline else None,
                level_group_count=len(controlled),
                group_peak_rms=[max(r['rms'] for r in g) for g in controlled],
                scope='Instruction-to-confirmation window; operator reports three claps. Not exact physical onset timestamps.')
    (directory / 'reviewed_results.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
