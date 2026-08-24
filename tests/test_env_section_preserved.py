"""Regression: the structured ``env`` section must survive config loading.

``env.name``'s flat alias in ``_FLATTEN_MAP`` is literally ``env`` — the same
name as the structured section container. ``_resolve_layer_format_duplicates``
used to pop it, silently deleting the whole ``env`` dict (and with it
``skill_init``, ``data_path``, ``split_*``, ``workers``, ...) from every loaded
config. See /root/PROJECTS/metodoloji/skillopt/README.md.
"""
from __future__ import annotations

import textwrap

from skillopt.config import _load_yaml, flatten_config, load_config


def test_base_env_section_survives_load(tmp_path):
    base = tmp_path / "base.yaml"
    base.write_text(
        textwrap.dedent(
            """\
            env:
              name: ""
              skill_init: ""
              split_mode: ratio
              split_seed: 42
              data_path: ""
              split_output_dir: ""
              exec_timeout: 120
              out_root: ""
            train:
              num_epochs: 3
            """
        ),
        encoding="utf-8",
    )
    cfg = _load_yaml(str(base))
    assert isinstance(cfg["env"], dict)
    assert cfg["env"]["split_seed"] == 42
    assert cfg["env"]["out_root"] == ""


def test_child_env_merges_into_base_env(tmp_path):
    base = tmp_path / "base.yaml"
    base.write_text(
        "env:\n  name: ''\n  split_seed: 42\n  exec_timeout: 120\n",
        encoding="utf-8",
    )
    child = tmp_path / "child.yaml"
    child.write_text(
        "_base_: base.yaml\n"
        "env:\n  name: metodoloji\n  workers: 8\n",
        encoding="utf-8",
    )
    cfg = load_config(str(child))
    assert cfg["env"]["name"] == "metodoloji"
    assert cfg["env"]["workers"] == 8
    assert cfg["env"]["exec_timeout"] == 120  # inherited from base


def test_flat_env_name_alone_keeps_structured_env(tmp_path):
    # Legacy flat config: env is a scalar name, other env fields live flat.
    config = tmp_path / "flat.yaml"
    config.write_text(
        "env: searchqa\n"
        "workers: 24\n"
        "split_dir: data/searchqa_split\n",
        encoding="utf-8",
    )
    cfg = _load_yaml(str(config))
    flat = flatten_config(cfg)
    assert flat["env"] == "searchqa"
    assert flat["workers"] == 24


def test_dotted_env_override_merges_into_env_dict(tmp_path):
    base = tmp_path / "base.yaml"
    base.write_text(
        "env:\n  name: metodoloji\n  workers: 8\n",
        encoding="utf-8",
    )
    cfg = load_config(str(base), overrides=["env.workers=16", "env.limit=4"])
    assert cfg["env"]["workers"] == 16
    assert cfg["env"]["limit"] == 4
    assert cfg["env"]["name"] == "metodoloji"
