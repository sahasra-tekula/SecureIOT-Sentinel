import { test } from 'node:test'
import assert from 'node:assert/strict'
import { errorMessage } from '../src/services/api.js'

test('failed sign-in explains which local credentials to use without revealing a password', () => {
  const message = errorMessage({ response: { status: 401 }, config: { url: '/auth/me' } })
  assert.match(message, /backend\/\.env/)
  assert.match(message, /Copy only the value after =/)
})
