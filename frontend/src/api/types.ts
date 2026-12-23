export type Health = { status: 'ok' }

export type ApiError = {
  code: string
  message: string
  retryable: boolean
  trace_id: string
}
