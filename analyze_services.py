import re
import json
from collections import Counter
import pandas as pd


def is_arabic(text: str) -> bool:
    if not isinstance(text, str):
        return False
    return bool(re.search(r"[\u0600-\u06FF]", text))


def normalize_services(raw: str):
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return None, []
    s = str(raw).strip()
    if s == "":
        return None, []
    # replace common separators with comma
    s2 = re.sub(r"[\n\r]+", " ", s)
    s2 = re.sub(r"[–—\\/\\|;]+", ",", s2)
    s2 = re.sub(r",\s*", ",", s2)
    # split tokens
    tokens = [t.strip().lower() for t in re.split(r",", s2) if t.strip()]
    normalized = []
    needs_translation = False
    for t in tokens:
        if is_arabic(t):
            needs_translation = True
            normalized.append(t)
            continue
        # map variants
        if "withdraw" in t or "cash dispenser" in t or t.startswith("سحب") or "withdrawal" in t or "withdraw only" in t or t == "withdraws" or t == "withdraw only":
            normalized.append("withdrawal")
            continue
        if "deposit" in t or "depos" in t:
            normalized.append("deposit")
            continue
        if "forex" in t or "exchange" in t or "changing" in t or "change" in t or "صرف" in t:
            normalized.append("Forex")
            continue
        # for words like 'full function' or 'cash dispenser only' treat as withdrawal if unclear
        if "full function" in t or "cash dispenser" in t or "only" in t:
            normalized.append("withdrawal")
            continue
        # unrecognized english token -> mark as other (will be replaced by 'withdrawal' per rule)
        normalized.append("OTHER::%s" % t)

    return (None if needs_translation else list(dict.fromkeys(normalized))), normalized


def main():
    csv_path = r"d:/NTI-DataAnalysis/tasks/01/atms_encoded.csv"
    out_csv = r"d:/NTI-DataAnalysis/tasks/01/atms_encoded_cleaned.csv"
    df = pd.read_csv(csv_path, dtype=str)

    services = df.get('services')
    counter = Counter()
    for v in services.fillna(""):
        counter[v if v is not None else ""] += 1

    # analyze unique values
    unique_values = dict(counter)

    # process rows
    cleaned = []
    non_english_values = Counter()
    other_replaced = 0
    missing_replaced = 0
    multilabel_count = 0

    for idx, raw in enumerate(services):
        cleaned_tokens, parsed = normalize_services(raw)
        if cleaned_tokens is None:
            # contains Arabic or needs translation -> collect and keep original
            non_english_values[str(raw).strip()] += 1
            cleaned.append(str(raw).strip())
            continue
        if len(cleaned_tokens) == 0:
            # missing -> replace with 'withdrawal'
            missing_replaced += 1
            cleaned.append('withdrawal')
            continue
        # replace any OTHER:: tokens with 'withdrawal' per rule
        final_tokens = []
        for t in cleaned_tokens:
            if t.startswith('OTHER::'):
                other_replaced += 1
                final_tokens.append('withdrawal')
            else:
                final_tokens.append(t)
        final_tokens = list(dict.fromkeys(final_tokens))
        if len(final_tokens) > 1:
            multilabel_count += 1
        cleaned.append('|'.join(final_tokens))

    df['services_clean'] = cleaned
    df.to_csv(out_csv, index=False)

    summary = {
        'unique_original_count': len(unique_values),
        'unique_original_samples': list(unique_values.items())[:30],
        'missing_replaced': int(missing_replaced),
        'other_replaced': int(other_replaced),
        'non_english_unique_count': len(non_english_values),
        'non_english_samples': list(non_english_values.items())[:30],
        'multilabel_rows': int(multilabel_count),
        'cleaned_output_csv': out_csv
    }

    print(json.dumps(summary, ensure_ascii=False, indent=2))

    # dump lists for user's review
    with open(r"d:/NTI-DataAnalysis/tasks/01/services_unique.json", 'w', encoding='utf-8') as f:
        json.dump(unique_values, f, ensure_ascii=False, indent=2)

    with open(r"d:/NTI-DataAnalysis/tasks/01/services_non_english.json", 'w', encoding='utf-8') as f:
        json.dump(dict(non_english_values), f, ensure_ascii=False, indent=2)


if __name__ == '__main__':
    main()
