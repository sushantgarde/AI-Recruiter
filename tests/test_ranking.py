import pytest
from rank import RankConfig

def test_rank_config_weights_validation():
    with pytest.raises(ValueError):
        # Trigger explicit validation error by configuring weights that don't sum to 1.0
        RankConfig(weights={"semantic": 0.1})