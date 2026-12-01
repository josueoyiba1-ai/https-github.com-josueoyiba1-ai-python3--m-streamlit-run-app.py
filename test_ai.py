import json
from types import SimpleNamespace
from unittest.mock import Mock
import pandas as pd
import pytest
from ai_analysis import payload,generate_report

def data():
    return pd.DataFrame([dict(exercice=2025,indicateur='ROE',valeur=12,unite='%'),dict(exercice=2025,indicateur='CAF',valeur=float('nan'),unite='montant')])

def test_payload():
    rows=json.loads(payload(data())); assert rows[1]['valeur'] is None and rows[0]['valeur']==12

def test_mock_api():
    c=Mock(); c.responses.create.return_value=SimpleNamespace(status='completed',output_text='Diagnostic fictif')
    assert generate_report(data(),client=c)=='Diagnostic fictif'
    assert c.responses.create.call_args.kwargs['store'] is False

def test_incomplete():
    c=Mock(); c.responses.create.return_value=SimpleNamespace(status='incomplete',output_text='partiel')
    with pytest.raises(RuntimeError): generate_report(data(),client=c)

def test_empty():
    with pytest.raises(ValueError): payload(data().iloc[1:])
