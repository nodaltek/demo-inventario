import { type FormEvent, useCallback, useEffect, useState } from 'react'
import {
  type Alerta,
  type Movimiento,
  type Producto,
  type Reporte,
  ErrorApi,
  descargarCsv,
  enviar,
  obtener,
  sesion,
} from './api'

const pesos = new Intl.NumberFormat('es-MX', { style: 'currency', currency: 'MXN' })

export default function App() {
  const [dentro, setDentro] = useState(Boolean(sesion.token))
  const salir = useCallback(() => {
    sesion.cerrar()
    setDentro(false)
  }, [])
  return dentro ? <Panel salir={salir} /> : <Login entrar={() => setDentro(true)} />
}

function Login({ entrar }: { entrar: () => void }) {
  const [error, setError] = useState('')

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const datos = Object.fromEntries(new FormData(e.currentTarget))
    try {
      const { token } = await enviar<{ token: string }>('login/', datos)
      sesion.guardar(token)
      entrar()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  return (
    <form className="login tarjeta" onSubmit={onSubmit}>
      <h1>Demo Inventario</h1>
      <label>
        Usuario
        <input name="username" autoComplete="username" required />
      </label>
      <label>
        Contraseña
        <input name="password" type="password" autoComplete="current-password" required />
      </label>
      <button>Entrar</button>
      {error && <p role="alert" className="error">{error}</p>}
    </form>
  )
}

function Panel({ salir }: { salir: () => void }) {
  const [productos, setProductos] = useState<Producto[]>([])
  const [movimientos, setMovimientos] = useState<Movimiento[]>([])
  const [alertas, setAlertas] = useState<Alerta[]>([])
  const [reporte, setReporte] = useState<Reporte>()
  const [error, setError] = useState('')

  const fallo = useCallback(
    (err: unknown) => {
      if (err instanceof ErrorApi && err.status === 401) salir()
      else setError((err as Error).message)
    },
    [salir],
  )

  const cargar = useCallback(async () => {
    try {
      const [p, m, a, r] = await Promise.all([
        obtener<Producto[]>('productos/'),
        obtener<Movimiento[]>('movimientos/'),
        obtener<Alerta[]>('alertas/'),
        obtener<Reporte>('reporte/'),
      ])
      setProductos(p)
      setMovimientos(m)
      setAlertas(a)
      setReporte(r)
    } catch (err) {
      fallo(err)
    }
  }, [fallo])

  useEffect(() => {
    void cargar()
  }, [cargar])

  async function mover(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const formulario = e.currentTarget
    try {
      await enviar('movimientos/', Object.fromEntries(new FormData(formulario)))
      setError('')
      formulario.reset()
      await cargar()
    } catch (err) {
      fallo(err)
    }
  }

  return (
    <main>
      <header>
        <h1>Demo Inventario</h1>
        <button className="secundario" onClick={salir}>Salir</button>
      </header>

      {reporte && (
        <section className="cifras">
          <Cifra titulo="Productos" valor={reporte.productos} />
          <Cifra titulo="Unidades" valor={reporte.unidades} />
          <Cifra titulo="Valor del inventario" valor={pesos.format(Number(reporte.valor_inventario))} />
          <Cifra titulo="En mínimo o abajo" valor={reporte.bajo_minimo} />
        </section>
      )}

      {alertas.length > 0 && (
        <section className="alertas" aria-live="polite">
          {alertas.map((a) => (
            <p key={a.id}>
              <strong>Stock bajo:</strong> {a.producto_nombre} ({a.sku})
            </p>
          ))}
        </section>
      )}

      <form className="captura tarjeta" onSubmit={mover}>
        <label>
          Producto
          <select name="producto" required defaultValue="">
            <option value="" disabled>Elige…</option>
            {productos.map((p) => (
              <option key={p.id} value={p.id}>{p.nombre}</option>
            ))}
          </select>
        </label>
        <label>
          Tipo
          <select name="tipo">
            <option value="salida">Salida</option>
            <option value="entrada">Entrada</option>
          </select>
        </label>
        <label>
          Cantidad
          <input name="cantidad" type="number" min="1" required />
        </label>
        <button>Registrar</button>
        {error && <p role="alert" className="error">{error}</p>}
      </form>

      <section className="tarjeta">
        <div className="titulo">
          <h2>Existencias</h2>
          <button className="secundario" onClick={() => descargarCsv().catch(fallo)}>
            Descargar CSV
          </button>
        </div>
        <table>
          <thead>
            <tr><th>SKU</th><th>Producto</th><th>Precio</th><th>Stock</th><th>Mínimo</th></tr>
          </thead>
          <tbody>
            {productos.map((p) => (
              <tr key={p.id} className={p.bajo_minimo ? 'bajo' : ''}>
                <td>{p.sku}</td>
                <td>{p.nombre}</td>
                <td>{pesos.format(Number(p.precio))}</td>
                <td>{p.stock}</td>
                <td>{p.stock_minimo}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="tarjeta">
        <h2>Últimos movimientos</h2>
        {movimientos.length === 0 ? (
          <p>Aún no hay movimientos.</p>
        ) : (
          <table>
            <thead>
              <tr><th>Fecha</th><th>Producto</th><th>Tipo</th><th>Cantidad</th><th>Quedan</th></tr>
            </thead>
            <tbody>
              {movimientos.map((m) => (
                <tr key={m.id}>
                  <td>{new Date(m.creado).toLocaleString('es-MX')}</td>
                  <td>{m.producto_nombre}</td>
                  <td>{m.tipo}</td>
                  <td>{m.cantidad}</td>
                  <td>{m.stock_resultante}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </main>
  )
}

function Cifra({ titulo, valor }: { titulo: string; valor: string | number }) {
  return (
    <div className="tarjeta">
      <span>{titulo}</span>
      <strong>{valor}</strong>
    </div>
  )
}
