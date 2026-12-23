import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readProjectInfo } from '../src/views/projects/projectInfo.js'

test('pyproject.toml에서 이름, 설명, Python 버전을 읽는다', () => {
  const info = readProjectInfo('pyproject.toml', '[build-system]\nname = "x"\n[project]\nname = "shop"\ndescription = "재고"\nrequires-python = ">=3.11"\n')
  assert.deepEqual(info, { name: 'shop', description: '재고', python_version: '3.11.0' })
})

test('Dockerfile은 버전만, requirements.txt는 비워 둔다', () => {
  assert.equal(readProjectInfo('Dockerfile', 'FROM python:3.12.1-slim\n').python_version, '3.12.1')
  assert.deepEqual(readProjectInfo('requirements.txt', 'flask==3.0.0\n'), { name: '', description: '', python_version: '' })
})
