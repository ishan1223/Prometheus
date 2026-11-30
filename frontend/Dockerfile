# --- deps: install node_modules in isolation for layer caching ---
FROM node:20-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm install

# --- builder: compile the Next.js production build ---
FROM node:20-alpine AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

# --- runner: minimal image using Next.js standalone output ---
FROM node:20-alpine AS runner
WORKDIR /app

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1

RUN addgroup --system --gid 1001 nodejs \
    && adduser --system --uid 1001 prometheus

COPY --from=builder /app/public ./public
COPY --from=builder --chown=prometheus:nodejs /app/.next/standalone ./
COPY --from=builder --chown=prometheus:nodejs /app/.next/static ./.next/static

USER prometheus
EXPOSE 3000
ENV PORT=3000 HOSTNAME="0.0.0.0"

CMD ["node", "server.js"]
