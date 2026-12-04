"""Group related artifacts before splitting or sampling for human review."""

from collections import Counter, defaultdict, deque
from random import Random

from .config import SPLITS, Config


def _groups(rows):
    groups = {row["source_image_id"]: {row["source_image_id"]} for row in rows}
    for key in ("product_id", "source_url", "sha256", "pixel_sha256"):
        first_source = {}
        for row in rows:
            image = row["source_image_id"]
            other = first_source.setdefault(row[key], image)
            if groups[image] is not groups[other]:
                merged = groups[image] | groups[other]
                for member in merged:
                    groups[member] = merged

    grouped = defaultdict(list)
    for row in rows:
        grouped[min(groups[row["source_image_id"]])].append(row)
    return grouped


def _targets(total, weights):
    targets = {split: total * weights[split] // 100 for split in SPLITS}
    order = sorted(SPLITS, key=lambda split: total * weights[split] % 100, reverse=True)
    for split in order[:total - sum(targets.values())]:
        targets[split] += 1
    for split in SPLITS:
        if targets[split] == 0:
            donor = max(SPLITS, key=targets.get)
            targets[donor] -= 1
            targets[split] += 1
    return targets


def assign_partitions(rows: list[dict], config: Config) -> dict[str, tuple[str, str]]:
    grouped = _groups(rows)
    group_sizes = {group: len({row["source_image_id"] for row in members}) for group, members in grouped.items()}
    pilot_hashes = {item["sha256"] for item in config.pilot}
    pilot_pixels = {item["pixel_sha256"] for item in config.pilot}
    training_only = {
        group for group, members in grouped.items()
        if any(row["sha256"] in pilot_hashes or row["pixel_sha256"] in pilot_pixels for row in members)
    }
    targets = _targets(sum(group_sizes.values()), config.splits)
    actual = Counter(train=sum(group_sizes[group] for group in training_only))
    assignments = {group: "train" for group in training_only}
    order = sorted(grouped.keys() - training_only)
    Random(config.seed).shuffle(order)
    order.sort(key=group_sizes.get, reverse=True)
    if len(order) < sum(actual[split] == 0 for split in SPLITS):
        raise ValueError("Too few independent groups for three non-empty partitions.")
    for index, group in enumerate(order):
        empty = [split for split in SPLITS if not actual[split]]
        available = empty if len(order) - index == len(empty) else SPLITS
        split = max(available, key=lambda split: targets[split] - actual[split])
        actual[split] += group_sizes[group]
        assignments[group] = split

    return {
        row["source_image_id"]: (group, assignments[group])
        for group, members in grouped.items() for row in members
    }


def review_sample(rows: list[dict], size: int, seed: int) -> list[dict]:
    """Round-robin over product type and partition strata of the originals."""
    strata = defaultdict(list)
    for row in rows:
        if row["transform"] == "original":
            strata[row["product_type"], row["split"]].append(row)
    rng = Random(seed)
    keys = sorted(strata)
    rng.shuffle(keys)
    queues = []
    for key in keys:
        group = sorted(strata[key], key=lambda row: row["source_image_id"])
        rng.shuffle(group)
        queues.append(deque(group))
    sample = []
    while queues and len(sample) < size:
        queue = queues.pop(0)
        sample.append(queue.popleft())
        if queue:
            queues.append(queue)
    return sample
