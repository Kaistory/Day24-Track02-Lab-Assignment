# tests/test_encryption.py
import os
import json
import base64

import pandas as pd
import pytest

from src.encryption.vault import SimpleVault


@pytest.fixture
def vault(tmp_path):
    # Dùng key tạm trong tmp_path để không tạo .vault_key trong repo.
    return SimpleVault(master_key_path=str(tmp_path / ".vault_key"))


def test_roundtrip(vault):
    original = "Nguyen Van A - CCCD: 012345678901"
    encrypted = vault.encrypt_data(original)
    assert set(encrypted) == {"encrypted_dek", "ciphertext", "algorithm"}
    assert encrypted["algorithm"] == "AES-256-GCM"
    # Ciphertext không được chứa plaintext.
    assert "012345678901" not in encrypted["ciphertext"]
    decrypted = vault.decrypt_data(encrypted)
    assert decrypted == original


def test_unicode_roundtrip(vault):
    original = "Bệnh nhân Trần Thị Bích — Tiểu đường"
    assert vault.decrypt_data(vault.encrypt_data(original)) == original


def test_envelope_uses_fresh_dek(vault):
    # Mỗi lần encrypt sinh DEK mới -> encrypted_dek khác nhau.
    e1 = vault.encrypt_data("same text")
    e2 = vault.encrypt_data("same text")
    assert e1["encrypted_dek"] != e2["encrypted_dek"]
    assert e1["ciphertext"] != e2["ciphertext"]
    # nhưng cùng giải mã về plaintext gốc.
    assert vault.decrypt_data(e1) == vault.decrypt_data(e2) == "same text"


def test_dek_is_encrypted_not_plaintext(vault):
    # encrypted_dek phải KHÁC plaintext DEK (đã được KEK mã hoá).
    pdek, edek = vault.generate_dek()
    assert pdek != edek
    assert vault.decrypt_dek(edek) == pdek


def test_kek_persisted(tmp_path):
    key_path = str(tmp_path / ".vault_key")
    v1 = SimpleVault(master_key_path=key_path)
    payload = v1.encrypt_data("persisted secret")
    # Vault mới load lại cùng KEK -> giải mã được payload cũ.
    v2 = SimpleVault(master_key_path=key_path)
    assert v2.decrypt_data(payload) == "persisted secret"
    assert os.path.exists(key_path)


def test_encrypt_column(vault):
    df = pd.DataFrame({"cccd": ["012345678901", "098765432109"]})
    enc = vault.encrypt_column(df, "cccd")
    # Giá trị gốc không còn trong cột đã mã hoá.
    assert "012345678901" not in enc["cccd"].iloc[0]
    # Mỗi ô là JSON payload hợp lệ và giải mã về đúng giá trị gốc.
    payload = json.loads(enc["cccd"].iloc[0])
    assert vault.decrypt_data(payload) == "012345678901"
