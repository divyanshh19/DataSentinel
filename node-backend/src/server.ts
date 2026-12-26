import { createServer } from 'http'
import { Server } from 'socket.io'
import { app } from './app'
import { identify } from './middleware/auth'
import { startEvents } from './services/incidents'
import { log, origin, env } from './utils/config'
const server = createServer(app)
const io = new Server(server, { cors: { origin, credentials: true } })
io.use(async (socket, next) => {
  try {
    socket.data.user = await identify(socket.handshake.auth.token)
    next()
  } catch {
    next(new Error('Session expired'))
  }
})
io.on('connection', (socket) => {
  socket.join(socket.data.user.org)
  const expiry = setTimeout(() => socket.disconnect(), 900000)
  socket.on('disconnect', () => clearTimeout(expiry))
})
startEvents(io)
server.listen(Number(env.PORT || 3000), () => log.info('DataSentinel gateway ready'))
