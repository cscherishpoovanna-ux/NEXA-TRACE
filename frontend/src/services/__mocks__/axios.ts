import { vi } from 'vitest'

export const mockPost = vi.fn()
export const mockGet = vi.fn()
export const mockPatch = vi.fn()
export const mockDelete = vi.fn()

const mockAxiosInstance = {
  post: mockPost,
  get: mockGet,
  patch: mockPatch,
  delete: mockDelete,
  interceptors: {
    request: { use: vi.fn() },
    response: { use: vi.fn() },
  },
}

const mockCreate = vi.fn(() => mockAxiosInstance)

const mockAxios = {
  default: {
    create: mockCreate,
  },
}

export default mockAxios
