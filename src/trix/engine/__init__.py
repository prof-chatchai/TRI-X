"""TRI-X engine v2: three-valued guideline rules, uncertainty vector, G1-G5 routing."""
from .ask import ask_first  # noqa: F401
from .router import ROUND2, Policy, decide, explain, policy_family  # noqa: F401
