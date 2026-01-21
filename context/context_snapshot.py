# context/context_snapshot.py

class ContextSnapshot:
    def __init__(self, htf_bias=None):
        self.htf_bias = htf_bias

    def as_dict(self):
        return {
            "htf_bias": self.htf_bias.value if self.htf_bias else None
        }
