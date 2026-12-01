import re
import sqlite3
import pytest
from fastapi.testclient import TestClient
from app.main import create_app
from app import db

@pytest.fixture
def site(tmp_path):
    path = tmp_path / 'test.sqlite3'
    with TestClient(create_app(path)) as client:
        yield client, path


def ids(response, kind):
    return set(map(int, re.findall(rf'data-{kind}="(\d+)"', response.text)))


def test_client_directory(site):
    c, _ = site
    r = c.get('/clients')
    assert r.status_code == 200 and ids(r, 'client') == {1,2,3,4,5}
    for cid, name, email, _, company in db.CLIENTS:
        row = re.search(rf'<tr data-client="{cid}">(.*?)</tr>', r.text).group(1)
        assert name in row and email in row and f'/clients/{cid}' in row
        assert f'class="count">{sum(p[1] == cid for p in db.PROPERTIES)}</span>' in row
        from html import escape
        assert escape(company) in row

@pytest.mark.parametrize('query,expected', [('ELENA',{1}),('DANIEL@EXAMPLE',{2}),('',{1,2,3,4,5}),('   ',{1,2,3,4,5}),('%',set()),('_',set()),("' OR 1=1 --",set())])
def test_search(site, query, expected):
    c, _ = site
    r = c.get('/clients', params={'q':query})
    assert r.status_code == 200 and ids(r,'client') == expected


def test_contact_and_properties(site):
    c,_ = site
    for cid,name,email,phone,company in db.CLIENTS:
        r = c.get(f'/clients/{cid}')
        assert r.status_code == 200 and all(v in r.text for v in [name,email,phone])
        from html import escape
        assert escape(company) in r.text
        expected = [p for p in db.PROPERTIES if p[1] == cid]
        assert ids(r,'property') == {p[0] for p in expected}
        for p in expected:
            assert all(v in r.text for v in p[2:])
        if not expected:
            assert 'No properties registered' in r.text


def test_property_inventory(site):
    c,_ = site
    r = c.get('/properties')
    assert r.status_code == 200 and ids(r,'property') == set(range(1,9))
    for pid,cid,*fields in db.PROPERTIES:
        row = re.search(rf'<tr data-property="{pid}">(.*?)</tr>',r.text).group(1)
        assert all(v in row for v in fields) and f'/clients/{cid}' in row
        assert next(v[1] for v in db.CLIENTS if v[0]==cid) in row


def test_dashboard(site):
    c,_ = site
    r = c.get('/')
    assert r.status_code == 200
    assert dict(re.findall(r'data-metric="(\w+)">(\d+)',r.text)) == {'clients':'5','properties':'8','available':'4','occupied':'4'}
    assert 'href="/clients"' in r.text and 'href="/properties"' in r.text

@pytest.mark.parametrize('client_id',['999','abc','-1','9223372036854775808','99999999999999999999999'])
def test_missing_client(site,client_id):
    c,_ = site
    r=c.get('/clients/'+client_id)
    assert r.status_code == 404 and 'Client not found' in r.text


def test_empty_search(site):
    c,_=site
    r=c.get('/clients?q=nobody')
    assert r.status_code==200 and 'No clients found' in r.text and 'View all clients' in r.text


def test_html_escaping(site):
    c,path=site
    payload='<script>alert(1)</script>'
    r=c.get('/clients',params={'q':payload})
    assert payload not in r.text and '&lt;script&gt;' in r.text
    with db.connection(path) as conn:
        conn.execute('UPDATE clients SET name=? WHERE id=1',(payload,))
    assert payload not in c.get('/clients/1').text
    assert '&lt;script&gt;' in c.get('/clients/1').text


def test_integrity_and_no_http_writes(site):
    c,path=site
    with pytest.raises(sqlite3.IntegrityError), db.connection(path) as conn:
        conn.execute('INSERT INTO properties VALUES (99,999,?,?,?,?)',('X','X','X','Available'))
    assert c.post('/clients').status_code == 405
    assert c.post('/properties').status_code == 405
    assert c.get('/docs').status_code == 404


def test_idempotent_seed(site):
    _,path=site
    db.initialize(path)
    assert db.stats(path)=={'clients':5,'properties':8,'available':4,'occupied':4}


def test_unicode_case_insensitive_search(site):
    c,path=site
    with db.connection(path) as conn:
        conn.execute('UPDATE clients SET name=? WHERE id=1',('Élena Vargas',))
    assert ids(c.get('/clients',params={'q':'élENA'}),'client') == {1}
