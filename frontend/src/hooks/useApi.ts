import { useMutation, useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'

// --- Auth Hooks ---
export function useLogin() {
  return useMutation({
    mutationFn: async (credentials: any) => {
      // Backend expects form data for token endpoint (OAuth2 password flow)
      const params = new URLSearchParams()
      params.append('username', credentials.email)
      params.append('password', credentials.password)
      const res = await api.post('/auth/token', params, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
      })
      return res.data
    }
  })
}

export function useRegister() {
  return useMutation({
    mutationFn: async (data: any) => {
      const res = await api.post('/auth/register', data)
      return res.data
    }
  })
}

// --- Document Hooks ---
export function useDocuments() {
  return useQuery({
    queryKey: ['documents'],
    queryFn: async () => {
      const res = await api.get('/documents')
      return res.data
    }
  })
}

export function useUploadDocument() {
  return useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData()
      formData.append('file', file)
      const res = await api.post('/documents/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      return res.data
    }
  })
}

export function useDeleteDocument() {
  return useMutation({
    mutationFn: async (id: string) => {
      const res = await api.delete(`/documents/${id}`)
      return res.data
    }
  })
}

// --- Council Hooks ---
export function useAskCouncil() {
  return useMutation({
    mutationFn: async (payload: { question: string; weights: any }) => {
      const res = await api.post('/questions/ask', payload)
      return res.data
    }
  })
}

// --- Preferences Hooks ---
export function usePreferences() {
  return useQuery({
    queryKey: ['preferences'],
    queryFn: async () => {
      const res = await api.get('/preferences')
      return res.data
    }
  })
}

export function useUpdatePreferences() {
  return useMutation({
    mutationFn: async (preferences: any) => {
      const res = await api.put('/preferences', preferences)
      return res.data
    }
  })
}
