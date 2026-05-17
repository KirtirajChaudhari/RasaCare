"""Canonical ID generation exception hierarchy."""

from __future__ import annotations


class CanonicalizationError(Exception):
    """Base error for canonicalization infrastructure failures."""


class InvalidEntityType(CanonicalizationError):
    """Raised when an unsupported semantic entity type is requested."""


class CanonicalIDCollision(CanonicalizationError):
    """Raised when a canonical ID already exists in the repository."""


class SequenceCorruption(CanonicalizationError):
    """Raised when persistent sequence state is missing or inconsistent."""


class InvalidCanonicalIDFormat(CanonicalizationError):
    """Raised when a canonical ID does not match its ontology namespace."""
