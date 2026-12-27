export type Producto = {
  id: number
  sku: string
  nombre: string
  precio: string
  stock: number
  stock_minimo: number
  bajo_minimo: boolean
}
export type Movimiento = {
  id: number
  producto_nombre: string
  tipo: 'entrada' | 'salida'
  cantidad: number
  stock_resultante: number
  usuario: string
  creado: string
}
export type Alerta = { id: number; producto_nombre: string; sku: string; stock: number }
export type Reporte = {
  productos: number
  unidades: number
  valor_inventario: string
  bajo_minimo: number
}

// sessionStorage: el token se borra al cerrar la pestaña.
export const sesion = {
  get token() {
    return sessionStorage.getItem('token')
  },
  guardar: (token: string) => sessionStorage.setItem('token', token),
  cerrar: () => sessionStorage.removeItem('token'),
}

export class ErrorApi extends Error {
  constructor(
    public status: number,
    mensaje: string,
  ) {
    super(mensaje)
  }
}

async function pedir(ruta: string, cuerpo?: unknown) {
  const headers: Record<string, string> = {}
  if (sesion.token) headers.Authorization = `Token ${sesion.token}`
  if (cuerpo) headers['Content-Type'] = 'application/json'
  const respuesta = await fetch(`/api/${ruta}`, {
    method: cuerpo ? 'POST' : 'GET',
    headers,
    body: cuerpo ? JSON.stringify(cuerpo) : undefined,
  })
  if (!respuesta.ok) {
    const datos = await respuesta.json().catch(() => ({}))
    const mensaje = Object.values(datos).flat().join(' ') || `Error ${respuesta.status}`
    throw new ErrorApi(respuesta.status, mensaje)
  }
  return respuesta
}

export const obtener = <T>(ruta: string): Promise<T> => pedir(ruta).then((r) => r.json())
export const enviar = <T>(ruta: string, cuerpo: unknown): Promise<T> =>
  pedir(ruta, cuerpo).then((r) => r.json())

export async function descargarCsv() {
  const blob = await (await pedir('reporte.csv')).blob()
  const enlace = document.createElement('a')
  enlace.href = URL.createObjectURL(blob)
  enlace.download = 'inventario.csv'
  enlace.click()
  URL.revokeObjectURL(enlace.href)
}
