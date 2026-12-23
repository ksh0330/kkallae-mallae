import assert from 'node:assert/strict'
import test from 'node:test'
import { bodyParts } from '../src/views/community/bodyParts.js'

test('splits fenced code and keeps the rest as text', () => {
  assert.deepEqual(bodyParts('앞\r\n```python\n  x = "<b>"\n```\n뒤'), [
    { text: '앞' }, { code: '  x = "<b>"', language: 'python' }, { text: '뒤' },
  ])
})

test('leaves an unclosed fence as written', () => {
  assert.deepEqual(bodyParts('```\nabc'), [{ text: '```\nabc' }])
})
