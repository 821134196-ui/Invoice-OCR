export interface InvoiceItem {
  id: string
  invoiceId: string
  lineNumber: number
  itemName?: string
  specification?: string
  unit?: string
  quantity?: number
  unitPrice?: number
  amount: number
  taxRate?: number
  taxAmount: number
  itemBbox?: string
  createdAt: string
  updatedAt: string
}

export interface Invoice {
  id: string
  invoiceCode?: string
  invoiceNumber?: string
  invoiceDate?: string
  buyerName?: string
  buyerTaxNumber?: string
  buyerAddressPhone?: string
  buyerBankAccount?: string
  sellerName?: string
  sellerTaxNumber?: string
  sellerAddressPhone?: string
  sellerBankAccount?: string
  amount: number
  taxAmount: number
  totalAmount: number
  taxRate?: number
  invoiceType?: string
  invoiceCategory?: string
  remark?: string
  originalFileId?: string
  originalFileName?: string
  originalFileUrl?: string
  isDuplicate: boolean
  isVerified: boolean
  verificationStatus?: string
  recognitionAccuracy?: number
  recognitionTimeMs?: number
  createdAt: string
  updatedAt: string
  items: InvoiceItem[]
}

export interface RecognitionTask {
  taskId: string
  status: 'PENDING' | 'PROCESSING' | 'SUCCESS' | 'FAILED'
  fileName?: string
  createdAt: string
}

export interface RecognitionResult {
  taskId: string
  status: 'PENDING' | 'PROCESSING' | 'SUCCESS' | 'FAILED'
  invoice?: Invoice
  errorMessage?: string
  recognitionTimeMs?: number
}

export interface UploadResponse {
  taskIds: string[]
  totalFiles: number
}

export interface InvoiceListResponse {
  total: number
  page: number
  pageSize: number
  items: Invoice[]
}

export interface DailyStatistics {
  date: string
  totalRecognitions: number
  successfulRecognitions: number
  failedRecognitions: number
  averageAccuracy: number
  averageRecognitionTimeMs: number
  duplicatesFound: number
}

export interface FieldAccuracy {
  fieldName: string
  totalCount: number
  correctCount: number
  accuracy: number
}

export interface OverviewStatistics {
  totalRecognitions: number
  successfulRecognitions: number
  failedRecognitions: number
  averageAccuracy: number
  averageRecognitionTimeMs: number
  duplicatesFound: number
}

export interface AccuracyStatisticsResponse {
  dailyStatistics: DailyStatistics[]
  fieldAccuracy: FieldAccuracy[]
  overallStatistics: OverviewStatistics
}

export interface DuplicateCheckResponse {
  isDuplicate: boolean
  existingInvoice?: Invoice
  message: string
}

export interface FileUploadItem {
  uid: string
  name: string
  status: 'uploading' | 'done' | 'error' | 'recognizing' | 'success' | 'failed'
  percent?: number
  file: File
  taskId?: string
  invoice?: Invoice
  errorMessage?: string
  recognitionTimeMs?: number
}

export interface FilterParams {
  page?: number
  pageSize?: number
  startDate?: string
  endDate?: string
  sellerTaxNumber?: string
  minAmount?: number
  maxAmount?: number
  isDuplicate?: boolean
}

export interface ExportRequest {
  invoiceIds: string[]
  format: 'excel' | 'csv' | 'json'
}
