import { useState, useEffect, useCallback, useRef } from 'react'

export interface DataPoint {
  source: string
  tag: string
  value: number | boolean | string
  quality: 'Good' | 'Bad' | 'Uncertain' | 'NotAvailable'
  timestamp: string
}

export interface WebSocketMessage {
  type: 'data' | 'status' | 'error' | 'current_values' | 'state' | 'pong' | 'subscribed' | 'unsubscribed'
  payload: unknown
  timestamp: string
}

interface UseWebSocketReturn {
  isConnected: boolean
  connectionStatus: string
  dataPoints: Map<string, DataPoint>
  latestData: DataPoint[]
  engineState: EngineState | null
  sendMessage: (message: object) => void
  requestCurrentValues: () => void
  requestState: () => void
}

interface EngineState {
  scenario: string | null
  status: string
  current_step: number
  total_steps: number
  elapsed_time: number
  time_scale: number
  started_at: string | null
  error: string | null
  active_patterns: number
  simulators: string[]
}

const WS_URL = `ws://${window.location.hostname}:8000/ws/data`

export function useWebSocket(): UseWebSocketReturn {
  const [isConnected, setIsConnected] = useState(false)
  const [connectionStatus, setConnectionStatus] = useState('Disconnected')
  const [dataPoints, setDataPoints] = useState<Map<string, DataPoint>>(new Map())
  const [latestData, setLatestData] = useState<DataPoint[]>([])
  const [engineState, setEngineState] = useState<EngineState | null>(null)
  
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null)
  const reconnectAttempts = useRef(0)

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return

    setConnectionStatus('Connecting...')
    
    try {
      const ws = new WebSocket(WS_URL)
      wsRef.current = ws

      ws.onopen = () => {
        setIsConnected(true)
        setConnectionStatus('Connected')
        reconnectAttempts.current = 0
        
        // Request current values on connect
        ws.send(JSON.stringify({ type: 'get_current' }))
        ws.send(JSON.stringify({ type: 'get_state' }))
      }

      ws.onmessage = (event) => {
        try {
          const message: WebSocketMessage = JSON.parse(event.data)
          handleMessage(message)
        } catch (e) {
          console.error('Failed to parse WebSocket message:', e)
        }
      }

      ws.onclose = () => {
        setIsConnected(false)
        setConnectionStatus('Disconnected')
        wsRef.current = null
        
        // Attempt to reconnect with exponential backoff
        const delay = Math.min(1000 * Math.pow(2, reconnectAttempts.current), 30000)
        reconnectAttempts.current++
        
        setConnectionStatus(`Reconnecting in ${delay / 1000}s...`)
        reconnectTimeoutRef.current = setTimeout(connect, delay)
      }

      ws.onerror = () => {
        setConnectionStatus('Connection error')
      }
    } catch (e) {
      console.error('WebSocket connection error:', e)
      setConnectionStatus('Connection failed')
    }
  }, [])

  const handleMessage = useCallback((message: WebSocketMessage) => {
    switch (message.type) {
      case 'data':
        const dataPoint = message.payload as DataPoint
        setDataPoints(prev => {
          const newMap = new Map(prev)
          const key = `${dataPoint.source}.${dataPoint.tag}`
          newMap.set(key, dataPoint)
          return newMap
        })
        setLatestData(prev => {
          const newData = [dataPoint, ...prev.slice(0, 99)]
          return newData
        })
        break
        
      case 'current_values':
        const values = message.payload as DataPoint[]
        setDataPoints(prev => {
          const newMap = new Map(prev)
          values.forEach(dp => {
            const key = `${dp.source}.${dp.tag}`
            newMap.set(key, dp)
          })
          return newMap
        })
        break
        
      case 'state':
        setEngineState(message.payload as EngineState)
        break
        
      case 'status':
        // Handle status updates
        break
        
      case 'error':
        console.error('WebSocket error:', message.payload)
        break
    }
  }, [])

  const sendMessage = useCallback((message: object) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message))
    }
  }, [])

  const requestCurrentValues = useCallback(() => {
    sendMessage({ type: 'get_current' })
  }, [sendMessage])

  const requestState = useCallback(() => {
    sendMessage({ type: 'get_state' })
  }, [sendMessage])

  useEffect(() => {
    connect()
    
    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
      }
      if (wsRef.current) {
        wsRef.current.close()
      }
    }
  }, [connect])

  // Periodic state refresh
  useEffect(() => {
    const interval = setInterval(() => {
      if (isConnected) {
        requestState()
      }
    }, 2000)
    
    return () => clearInterval(interval)
  }, [isConnected, requestState])

  return {
    isConnected,
    connectionStatus,
    dataPoints,
    latestData,
    engineState,
    sendMessage,
    requestCurrentValues,
    requestState,
  }
}

