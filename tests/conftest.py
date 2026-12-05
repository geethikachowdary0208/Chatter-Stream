import os
import shutil
import pytest

from app import create_app
from app.models import db
from config import TestingConfig


@pytest.fixture()
def app():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
    if os.path.isdir(TestingConfig.UPLOAD_FOLDER):
        shutil.rmtree(TestingConfig.UPLOAD_FOLDER, ignore_errors=True)


@pytest.fixture()
def client(app):
    return app.test_client()
