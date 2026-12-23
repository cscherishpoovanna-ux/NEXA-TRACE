import { useState } from 'react'
import { useSearchParams, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api, getApiErrorMessage } from '@/services/api'
import { Loader2, Image, X, ArrowLeft } from 'lucide-react'
import { format } from 'date-fns'

const reportSchema = z.object({
  type: z.enum(['LOST', 'FOUND']),
  title: z.string().min(3, 'Title must be at least 3 characters').max(100, 'Title must be less than 100 characters'),
  description: z.string().min(10, 'Description must be at least 10 characters').max(2000, 'Description must be less than 2000 characters'),
  category_id: z.number().min(1, 'Please select a category'),
  location_id: z.number().min(1, 'Please select a location'),
  color: z.string().max(50, 'Color must be 50 characters or less').optional(),
  brand: z.string().max(100, 'Brand must be 100 characters or less').optional(),
  serial_number: z.string().max(100, 'Serial number must be 100 characters or less').optional(),
  private_details: z.string().max(1000, 'Private details must be less than 1000 characters').optional(),
  contact_preference: z.enum(['EMAIL', 'PHONE', 'IN_APP']),
  date_lost_found: z.string().min(1, 'Please select a date'),
})

type ReportForm = z.infer<typeof reportSchema>

export function NewReport() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [images, setImages] = useState<File[]>([])
  const [previews, setPreviews] = useState<string[]>([])
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')

  // Normalize type param (handle both uppercase and lowercase from URLs)
  const typeParam = searchParams.get('type')?.toUpperCase()
  const defaultType = (typeParam === 'FOUND' ? 'FOUND' : 'LOST') as 'LOST' | 'FOUND'

  const {
    data: categories,
    isLoading: isLoadingCategories,
    error: categoriesError,
  } = useQuery({
    queryKey: ['categories'],
    queryFn: () => api.getCategories(),
  })

  const {
    data: locations,
    isLoading: isLoadingLocations,
    error: locationsError,
  } = useQuery({
    queryKey: ['locations'],
    queryFn: () => api.getLocations(),
  })

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<ReportForm>({
    resolver: zodResolver(reportSchema),
    defaultValues: {
      type: defaultType,
      contact_preference: 'IN_APP',
      date_lost_found: format(new Date(), 'yyyy-MM-dd'),
    },
  })

  const createMutation = useMutation({
    mutationFn: (formData: FormData) => api.createReport(formData),
    onSuccess: () => {
      // Invalidate reports queries - using partial key match to invalidate ['reports', filters] variants
      queryClient.invalidateQueries({ queryKey: ['reports'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      // Use refetchQueries to force active queries to update immediately
      queryClient.refetchQueries({ queryKey: ['reports'], exact: false })
      navigate('/reports')
    },
    onError: (err: unknown) => {
      const axiosError = err as { response?: { data?: { message?: string } } }
      setError(axiosError.response?.data?.message || 'Failed to create report. Please try again.')
    },
  })

  const handleImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || [])
    const validFiles = files.filter(file => {
      if (!file.type.startsWith('image/')) {
        setError('Only image files are allowed')
        return false
      }
      if (file.size > 5 * 1024 * 1024) {
        setError('Each image must be less than 5MB')
        return false
      }
      return true
    })

    if (images.length + validFiles.length > 5) {
      setError('Maximum 5 images allowed')
      return
    }

    validFiles.forEach(file => {
      const reader = new FileReader()
      reader.onload = (event) => {
        setPreviews(prev => [...prev, event.target?.result as string])
      }
      reader.readAsDataURL(file)
    })

    setImages(prev => [...prev, ...validFiles])
    setError('')
  }

  const removeImage = (index: number) => {
    setImages(prev => prev.filter((_, i) => i !== index))
    setPreviews(prev => prev.filter((_, i) => i !== index))
  }

  const onSubmit = async (data: ReportForm) => {
    setIsSubmitting(true)
    setError('')

    const formData = new FormData()
    formData.append('type', data.type)
    formData.append('title', data.title)
    formData.append('description', data.description)
    formData.append('category_id', String(data.category_id))
    formData.append('location_id', String(data.location_id))
    if (data.color) formData.append('color', data.color)
    if (data.brand) formData.append('brand', data.brand)
    if (data.serial_number) formData.append('serial_number', data.serial_number)
    formData.append('contact_preference', data.contact_preference)
    formData.append('date_lost_found', data.date_lost_found)
    if (data.private_details) {
      formData.append('private_details', data.private_details)
    }

    images.forEach((image) => {
      formData.append(`images`, image)
    })

    await createMutation.mutateAsync(formData)
    setIsSubmitting(false)
  }

  const watchedType = watch('type')

  return (
    <div className="min-h-screen bg-obsidian">
      <div className="max-w-3xl mx-auto p-4 lg:p-6">
        {/* Header */}
        <div className="flex items-center gap-4 mb-6">
          <button onClick={() => navigate(-1)} className="btn-ghost p-2">
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-chrome">Report {watchedType === 'LOST' ? 'Lost' : 'Found'} Item</h1>
            <p className="text-chrome-dark">
              {watchedType === 'LOST'
                ? 'Help others find your lost item by providing detailed information'
                : 'Report a found item so the owner can reclaim it'}
            </p>
          </div>
        </div>

        {error && (
          <div className="mb-6 p-4 rounded-lg bg-laser/10 border border-laser/30 text-laser text-sm animate-slide-down">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-6 animate-fade-in">
          {/* Type Selector */}
          <div className="card p-5">
            <label className="label">Report Type</label>
            <div className="flex gap-4 mt-2">
              {(['LOST', 'FOUND'] as const).map((type) => (
                <button
                  key={type}
                  type="button"
                  onClick={() => setValue('type', type)}
                  className={`flex-1 flex items-center justify-center gap-2 px-4 py-3 rounded-lg border-2 transition-all duration-200 ${
                    watchedType === type
                      ? 'border-laser bg-laser/10 text-laser'
                      : 'border-chrome/20 text-chrome-dark hover:border-chrome/40 hover:bg-obsidian-lighter'
                  }`}
                >
                  {type === 'LOST' ? (
                    <>
                      <span className="w-5 h-5 text-laser">⚠</span>
                      <span className="font-medium">Lost Item</span>
                    </>
                  ) : (
                    <>
                      <span className="w-5 h-5 text-green-400">✓</span>
                      <span className="font-medium">Found Item</span>
                    </>
                  )}
                </button>
              ))}
            </div>
          </div>

          {/* Basic Info */}
          <div className="card p-5 space-y-5">
            <h2 className="text-lg font-semibold text-chrome border-b border-chrome/20 pb-3">Basic Information</h2>

            <div>
              <label htmlFor="title" className="label">
                Title <span className="text-laser">*</span>
              </label>
              <input
                id="title"
                {...register('title')}
                className="input"
                placeholder={watchedType === 'LOST' ? 'e.g., Black MacBook Pro 16" with stickers' : 'e.g., Silver iPhone 13 found in library'}
                disabled={isSubmitting}
              />
              {errors.title && <p className="mt-1.5 text-sm text-laser">{errors.title.message}</p>}
            </div>

            <div>
              <label htmlFor="description" className="label">
                Description <span className="text-laser">*</span>
              </label>
              <textarea
                id="description"
                {...register('description')}
                rows={4}
                className="input resize-none"
                placeholder={watchedType === 'LOST'
                  ? 'Describe the item in detail: brand, model, color, distinguishing features, accessories, etc.'
                  : 'Describe where and when you found the item, its condition, and any distinguishing features.'}
                disabled={isSubmitting}
              />
              {errors.description && <p className="mt-1.5 text-sm text-laser">{errors.description.message}</p>}
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <div>
                <label htmlFor="category_id" className="label">
                  Category <span className="text-laser">*</span>
                </label>
                <select
                  id="category_id"
                  {...register('category_id', { valueAsNumber: true })}
                  className="input"
                  disabled={isSubmitting || isLoadingCategories || !!categoriesError || !categories?.length}
                >
                  <option value="">
                    {isLoadingCategories
                      ? 'Loading categories...'
                      : categoriesError
                        ? 'Categories unavailable'
                        : categories?.length
                          ? 'Select a category'
                          : 'No active categories available'}
                  </option>
                  {categories?.map((cat) => (
                    <option
                      key={cat.id}
                      value={cat.id}
                      style={cat.color ? { borderLeft: `4px solid ${cat.color}` } : undefined}
                    >
                      {cat.name}
                    </option>
                  ))}
                </select>
                {categoriesError && (
                  <p role="alert" className="mt-1.5 text-sm text-laser">
                    {getApiErrorMessage(categoriesError, 'Categories could not be loaded. Please try again.')}
                  </p>
                )}
                {!categoriesError && !isLoadingCategories && categories?.length === 0 && (
                  <p role="status" className="mt-1.5 text-sm text-chrome-dark">
                    No active categories are available.
                  </p>
                )}
                {errors.category_id && <p className="mt-1.5 text-sm text-laser">{errors.category_id.message}</p>}
              </div>

              <div>
                <label htmlFor="location_id" className="label">
                  Location <span className="text-laser">*</span>
                </label>
                <select
                  id="location_id"
                  {...register('location_id', { valueAsNumber: true })}
                  className="input"
                  disabled={isSubmitting || isLoadingLocations || !!locationsError || !locations?.length}
                >
                  <option value="">
                    {isLoadingLocations
                      ? 'Loading locations...'
                      : locationsError
                        ? 'Locations unavailable'
                        : locations?.length
                          ? 'Select a location'
                          : 'No active locations available'}
                  </option>
                  {locations?.map((loc) => (
                    <option key={loc.id} value={loc.id}>
                      {loc.building?.name ? `${loc.building.name} - ${loc.name}` : loc.name}
                    </option>
                  ))}
                </select>
                {locationsError && (
                  <p role="alert" className="mt-1.5 text-sm text-laser">
                    {getApiErrorMessage(locationsError, 'Locations could not be loaded. Please try again.')}
                  </p>
                )}
                {!locationsError && !isLoadingLocations && locations?.length === 0 && (
                  <p role="status" className="mt-1.5 text-sm text-chrome-dark">
                    No active locations are available.
                  </p>
                )}
                {errors.location_id && <p className="mt-1.5 text-sm text-laser">{errors.location_id.message}</p>}
              </div>
            </div>

            <div>
              <label htmlFor="color" className="label">
                Item Color
              </label>
              <input
                id="color"
                {...register('color')}
                className="input"
                placeholder="e.g., Black, #123456, Navy Blue"
                disabled={isSubmitting}
              />
              {errors.color && <p className="mt-1.5 text-sm text-laser">{errors.color.message}</p>}
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <div>
                <label htmlFor="brand" className="label">
                  Brand
                </label>
                <input
                  id="brand"
                  {...register('brand')}
                  className="input"
                  placeholder="e.g., Apple, Samsung, Nike"
                  disabled={isSubmitting}
                />
                {errors.brand && <p className="mt-1.5 text-sm text-laser">{errors.brand.message}</p>}
              </div>

              <div>
                <label htmlFor="serial_number" className="label">
                  Serial Number
                </label>
                <input
                  id="serial_number"
                  {...register('serial_number')}
                  className="input"
                  placeholder="e.g., XYZ123ABC456"
                  disabled={isSubmitting}
                />
                {errors.serial_number && <p className="mt-1.5 text-sm text-laser">{errors.serial_number.message}</p>}
              </div>
            </div>

            <div>
              <label htmlFor="date_lost_found" className="label">
                Date Lost/Found <span className="text-laser">*</span>
              </label>
              <input
                id="date_lost_found"
                type="date"
                max={format(new Date(), 'yyyy-MM-dd')}
                {...register('date_lost_found')}
                className="input"
                disabled={isSubmitting}
              />
              {errors.date_lost_found && <p className="mt-1.5 text-sm text-laser">{errors.date_lost_found.message}</p>}
            </div>
          </div>

          {/* Images */}
          <div className="card p-5 space-y-5">
            <h2 className="text-lg font-semibold text-chrome border-b border-chrome/20 pb-3 flex items-center justify-between">
              Images (Max 5)
              <span className="badge badge-chrome">{images.length}/5</span>
            </h2>

            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
              {previews.map((preview, index) => (
                <div key={index} className="relative aspect-square rounded-lg overflow-hidden bg-obsidian-lighter">
                  <img src={preview} alt={`Upload ${index + 1}`} className="w-full h-full object-cover" />
                  <button
                    type="button"
                    onClick={() => removeImage(index)}
                    className="absolute top-1 right-1 w-6 h-6 rounded-full bg-obsidian/80 text-chrome flex items-center justify-center hover:bg-laser hover:text-white transition-colors"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
              ))}

              {images.length < 5 && (
                <label className="relative aspect-square rounded-lg border-2 border-dashed border-chrome/30 hover:border-laser/50 transition-colors cursor-pointer group">
                  <input
                    type="file"
                    accept="image/*"
                    multiple
                    onChange={handleImageChange}
                    className="absolute inset-0 opacity-0 cursor-pointer"
                    disabled={isSubmitting}
                  />
                  <div className="flex flex-col items-center justify-center h-full p-4 text-center">
                    <div className={`w-12 h-12 rounded-full flex items-center justify-center transition-colors ${
                      images.length >= 5 ? 'bg-chrome/10 text-chrome-dark' : 'bg-laser/10 text-laser group-hover:bg-laser group-hover:text-white'
                    }`}>
                      <Image className="w-6 h-6" />
                    </div>
                    <span className="mt-2 text-xs font-medium text-chrome-dark group-hover:text-chrome">Add Photos</span>
                  </div>
                </label>
              )}
            </div>

            <p className="text-xs text-chrome-dark/60">
              Supported formats: JPG, PNG, WebP. Max 5MB per image. Photos help others identify the item.
            </p>
          </div>

          {/* Contact & Private Details */}
          <div className="card p-5 space-y-5">
            <h2 className="text-lg font-semibold text-chrome border-b border-chrome/20 pb-3">Contact & Private Details</h2>

            <div>
              <label htmlFor="contact_preference" className="label">
                Preferred Contact Method
              </label>
              <select
                id="contact_preference"
                {...register('contact_preference')}
                className="input"
                disabled={isSubmitting}
              >
                <option value="IN_APP">In-App Messages (Recommended)</option>
                <option value="EMAIL">Email</option>
                <option value="PHONE">Phone</option>
              </select>
            </div>

            <div>
              <label htmlFor="private_details" className="label">
                Private Details (Optional)
              </label>
              <textarea
                id="private_details"
                {...register('private_details')}
                rows={3}
                className="input resize-none"
                placeholder={watchedType === 'LOST'
                  ? 'Serial numbers, IMEI, passwords, exact location details, etc. (Only visible to staff and verified claimants)'
                  : 'Exact location found, condition details, items inside, etc. (Only visible to staff and verified claimants)'}
                disabled={isSubmitting}
              />
              <p className="mt-1.5 text-xs text-chrome-dark/60">
                This information is only visible to staff and verified claimants. Use for sensitive details that help verify ownership.
              </p>
            </div>
          </div>

          {/* Submit */}
          <div className="flex items-center justify-between gap-4 pt-4 border-t border-chrome/20">
            <button type="button" onClick={() => navigate(-1)} className="btn-secondary">
              <ArrowLeft className="w-4 h-4" />
              Back
            </button>
            <button
              type="submit"
              className="btn-primary flex-1 sm:flex-none py-3 text-lg"
              disabled={isSubmitting}
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Submitting...
                </>
              ) : (
                `Report ${watchedType === 'LOST' ? 'Lost' : 'Found'} Item`
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}