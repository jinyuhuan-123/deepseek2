// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import App from './App'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

it('app_mounts: checks the backend without claiming the model is ready', async () => {
  const request = vi.fn().mockResolvedValue(new Response('{"status":"ok"}'))
  vi.stubGlobal('fetch', request)
  const { container } = render(<App />)
  expect(container.childElementCount).toBeGreaterThan(0)
  expect(await screen.findByText('后端已连接')).toBeTruthy()
  expect(request.mock.calls[0][0]).toBe('/api/v1/health')
  expect(screen.getByText('模型尚未接入')).toBeTruthy()
})

it('offers a working retry after a failed API check', async () => {
  const request = vi.fn()
    .mockResolvedValueOnce(new Response('unavailable', { status: 503 }))
    .mockResolvedValueOnce(new Response('{"status":"ok"}'))
  vi.stubGlobal('fetch', request)
  render(<App />)
  expect(await screen.findByText('后端未连接')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: '重新检测' }))
  expect(await screen.findByText('后端已连接')).toBeTruthy()
})
