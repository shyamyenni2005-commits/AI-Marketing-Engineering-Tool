"""Transcription & Script Alignment checker for catching pronunciation mistakes."""
from typing import List, Dict, Any

class ScriptTranscriber:
    @staticmethod
    def verify_alignment(script_words: List[str], audio_word_timestamps: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Compares target script words against detected timestamps to locate mispronunciations."""
        detected_words = [item["text"].strip().lower() for item in audio_word_timestamps]
        mismatches = []

        for idx, target in enumerate(script_words):
            target_clean = "".join(filter(str.isalnum, target)).lower()
            if idx < len(detected_words):
                detected_clean = "".join(filter(str.isalnum, detected_words[idx])).lower()
                if target_clean != detected_clean:
                    mismatches.append({
                        "word_index": idx,
                        "expected": target,
                        "heard": detected_words[idx],
                        "timestamp_ms": audio_word_timestamps[idx]["offset_ms"]
                    })

        return {
            "is_perfect_read": len(mismatches) == 0,
            "mismatch_count": len(mismatches),
            "mismatches": mismatches
        }

transcriber = ScriptTranscriber()

