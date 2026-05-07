import axios from 'axios'
import type {
  Invoice,
  InvoiceListResponse,
  RecognitionTask,
  RecognitionResult,
  UploadResponse,
  FilterParams,
  ExportRequest,
  AccuracyStatisticsResponse,
  OverviewStatistics,
  DuplicateCheckResponse,
} from '@/types'

const API_BASE_URL = '/api/v1'

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const uploadApi = {
  uploadFiles: async (files: File[]): Promise<UploadResponse> => {
    const formData = new FormData()
    files.forEach((file) => {
      formData.append('files', file)
    })

    const response = await api.post('/upload/', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress: (progressEvent) => {
        console.log(
          'Upload progress:',
          (progressEvent.progress || 0) * 100
        )
      },
    })

    return response.data
  },

  getTaskStatus: async (taskId: string): Promise<RecognitionTask> => {
    const response = await api.get(`/upload/task/${taskId}`)
    return response.data
  },

  getRecognitionResult: async (
    taskId: string
  ): Promise<RecognitionResult> => {
    const response = await api.get(`/upload/result/${taskId}`)
    return response.data
  },
}

export const invoiceApi = {
  getInvoices: async (params: FilterParams): Promise<InvoiceListResponse> => {
    const queryParams: Record<string, string> = {}
    if (params.page !== undefined) queryParams.page = String(params.page)
    if (params.pageSize !== undefined) queryParams.page_size = String(params.pageSize)
    if (params.startDate) queryParams.start_date = params.startDate
    if (params.endDate) queryParams.end_date = params.endDate
    if (params.sellerTaxNumber) queryParams.seller_tax_number = params.sellerTaxNumber
    if (params.minAmount !== undefined) queryParams.min_amount = String(params.minAmount)
    if (params.maxAmount !== undefined) queryParams.max_amount = String(params.maxAmount)
    if (params.isDuplicate !== undefined) queryParams.is_duplicate = String(params.isDuplicate)

    const response = await api.get('/invoices/', { params: queryParams })
    return response.data
  },

  getInvoiceById: async (id: string): Promise<Invoice> => {
    const response = await api.get(`/invoices/${id}`)
    return response.data
  },

  updateInvoice: async (
    id: string,
    data: Partial<Invoice>
  ): Promise<Invoice> => {
    const response = await api.put(`/invoices/${id}`, data)
    return response.data
  },

  checkDuplicate: async (
    invoiceCode: string,
    invoiceNumber: string
  ): Promise<DuplicateCheckResponse> => {
    const response = await api.get(
      `/invoices/check-duplicate/${invoiceCode}/${invoiceNumber}`
    )
    return response.data
  },
}

export const exportApi = {
  exportInvoices: async (request: ExportRequest): Promise<Blob> => {
    const response = await api.post('/export/', request, {
      responseType: 'blob',
    })
    return response.data
  },
}

export const statisticsApi = {
  getOverview: async (
    startDate?: string,
    endDate?: string
  ): Promise<OverviewStatistics> => {
    const params: Record<string, string> = {}
    if (startDate) params.start_date = startDate
    if (endDate) params.end_date = endDate

    const response = await api.get('/statistics/overview', { params })
    return response.data
  },

  getDailyStatistics: async (
    startDate?: string,
    endDate?: string
  ): Promise<AccuracyStatisticsResponse> => {
    const params: Record<string, string> = {}
    if (startDate) params.start_date = startDate
    if (endDate) params.end_date = endDate

    const response = await api.get('/statistics/daily', { params })
    return response.data
  },
}

export default api
