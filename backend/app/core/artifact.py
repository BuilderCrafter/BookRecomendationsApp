from __future__ import annotations
from sqlalchemy.orm import Session
from database.models import Book, Rating # noqa
from app.services.artifact import build_artifact as build_artifact_reco, Artifact as ArtifactReco # noqa

def build_artifact(db: Session) -> ArtifactReco:
    return build_artifact_reco(db)
