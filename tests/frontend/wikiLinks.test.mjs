import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const { slug, linkCitations } = createRequire(import.meta.url)('../../api/static/links.js');

const files = ['/cart.py', '/src/catalog.py'];
const link = (md) => linkCitations(md, files, { repo: 'shop', lang: 'en' });

test('links a bare citation to the source viewer with its lines', () => {
  assert.equal(link('Sources: [/cart.py:4-10]'), 'Sources: [cart.py:4-10](#repo=shop&lang=en&file=cart.py&lines=4-10)');
});

test('replaces empty or dead link targets', () => {
  const expected = '[cart.py](#repo=shop&lang=en&file=cart.py)';
  assert.equal(link('[/cart.py]()'), expected);
  assert.equal(link('[/cart.py](/cart.py)'), expected);
});

test('resolves a file name that is unique among the sources', () => {
  assert.equal(link('[catalog.py:3]'), '[src/catalog.py:3](#repo=shop&lang=en&file=src%2Fcatalog.py&lines=3)');
});

test('leaves unknown files, ordinary links and code blocks alone', () => {
  const text = '[other.py] [docs](https://example.com) `[cart.py]`\n```python\nx = a[cart.py]\n```';
  assert.equal(link(text), text);
});

test('makes GitHub-style heading slugs', () => {
  assert.equal(slug('Shopping Cart Integration'), 'shopping-cart-integration');
  assert.equal(slug('Cart.total() Calculation'), 'carttotal-calculation');
});
