import { spawn } from 'node:child_process'
import { setTimeout as delay } from 'node:timers/promises'
import http from 'node:http'

const backendUrl = process.env.FLOW_BACKEND_URL
const backendHost = process.env.FLOW_BACKEND_HOST
const adminPassword = process.env.FLOW_ADMIN_PASSWORD
const graphHealthUrl = process.env.FLOW_GRAPH_HEALTH_URL
const settingsHealthUrl = process.env.FLOW_SETTINGS_HEALTH_URL

if (
  !backendUrl ||
  !backendHost ||
  !adminPassword ||
  !graphHealthUrl ||
  !settingsHealthUrl
) {
  throw new Error(
    'FLOW_BACKEND_URL, FLOW_BACKEND_HOST, FLOW_ADMIN_PASSWORD, FLOW_GRAPH_HEALTH_URL and FLOW_SETTINGS_HEALTH_URL are required'
  )
}

const healthTargets = [
  { name: 'Graph', url: new URL(graphHealthUrl) },
  { name: 'Settings', url: new URL(settingsHealthUrl) }
]
const startupDeadline = Date.now() + 10 * 60 * 1000
let ready = false
let lastResults = []

const probeBackend = (url) =>
  new Promise((resolve, reject) => {
    const request = http.get(
      url,
      (response) => {
        response.resume()
        resolve(response.statusCode ?? 0)
      }
    )

    request.setTimeout(3000, () => request.destroy(new Error('Health request timed out')))
    request.once('error', reject)
  })

console.log('Waiting for Graph and Settings health checks')
while (Date.now() < startupDeadline) {
  const results = await Promise.all(
    healthTargets.map(async ({ name, url }) => {
      try {
        return { name, status: await probeBackend(url) }
      } catch (error) {
        return { name, error: error instanceof Error ? error.message : String(error) }
      }
    })
  )

  if (results.every(({ status }) => status === 200)) {
    ready = true
    break
  }

  lastResults = results
  await delay(2000)
}

if (!ready) {
  const readinessFailure = lastResults
    .map(({ name, status, error }) => `${name}: ${status ? `HTTP ${status}` : error}`)
    .join('; ')
  throw new Error(
    `Graph and Settings did not become ready before the timeout (${readinessFailure})`
  )
}

console.log('Graph and Settings are ready; mounting Front and running the flow test')
const testProcess = spawn(
  'pnpm',
  [
    'exec',
    'vitest',
    '--config',
    './tests/integration/vitest.config.ts',
    '--run',
    './tests/integration/front-graphSettingsFlow.spec.ts'
  ],
  {
    cwd: '/workspace/web',
    stdio: 'inherit'
  }
)

const exitCode = await new Promise((resolve, reject) => {
  testProcess.once('error', reject)
  testProcess.once('exit', (code) => resolve(code ?? 1))
})

process.exitCode = exitCode
