<template>
  <div class="home">
    <header class="nav">
      <div class="nav-left">
        <span class="logo">⚛ Atoms</span>
        <nav class="nav-links">
          <a>定价</a>
          <a>灵感</a>
        </nav>
      </div>
      <div class="nav-right">
        <template v-if="auth.isAuthenticated">
          <span class="nav-email">{{ auth.user?.email }}</span>
          <button class="btn btn-ghost" @click="logout">退出</button>
        </template>
        <template v-else>
          <button class="btn btn-ghost" @click="goAuth('login')">登录</button>
          <button class="btn btn-primary" @click="goAuth('register')">注册</button>
        </template>
      </div>
    </header>

    <main class="hero">
      <div class="avatars">
        <span
          v-for="(emoji, i) in avatars"
          :key="i"
          class="avatar"
          :style="{ background: avatarColors[i % avatarColors.length] }"
          >{{ emoji }}</span
        >
      </div>
      <h1 class="headline">把想法变成<span class="hl">可销售</span>的产品</h1>
      <p class="subhead">AI 员工用于验证想法、构建产品并获取客户。几分钟内完成。无需编码。</p>

      <div class="prompt-card">
        <textarea
          v-model="prompt"
          class="prompt-input"
          rows="2"
          placeholder="描述你想要的应用，例如：写一个天气预报的 H5"
          @keydown.enter.exact.prevent="submit"
        ></textarea>
        <div class="prompt-actions">
          <button class="icon-btn" title="随机灵感" @click="shuffle">🎲</button>
          <button class="icon-btn" title="添加">＋</button>
          <div class="spacer"></div>
          <button class="btn btn-primary" :disabled="!prompt.trim() || loading" @click="submit">
            {{ loading ? '处理中…' : '开始 →' }}
          </button>
        </div>
      </div>

      <div class="examples">
        <button v-for="ex in examples" :key="ex" class="example-chip" @click="prompt = ex">
          {{ ex }}
        </button>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useWorkbenchStore } from '@/stores/workbench'

const router = useRouter()
const auth = useAuthStore()
const workbench = useWorkbenchStore()

const prompt = ref('')
const loading = ref(false)

const avatars = ['😀', '😎', '🤓', '😊', '🥳', '😄', '🤩', '😉', '🙂']
const avatarColors = [
  '#ffd6a5',
  '#caffbf',
  '#9bf6ff',
  '#a0c4ff',
  '#bdb2ff',
  '#ffc6ff',
  '#fdffb6',
  '#ffadad',
  '#b5ead7',
]
const examples = [
  '写一个天气预报的 H5',
  '做一个番茄钟计时器',
  '一个记账小应用',
  '生成一个个人名片页',
]

function shuffle() {
  prompt.value = examples[Math.floor(Math.random() * examples.length)]
}

function goAuth(mode: 'login' | 'register') {
  router.push({ name: 'auth', query: { mode } })
}

function logout() {
  auth.logout()
}

async function submit() {
  const text = prompt.value.trim()
  if (!text || loading.value) return

  if (!auth.isAuthenticated) {
    // Stash prompt, send user to auth; resume after login.
    auth.setPendingPrompt(text)
    router.push({ name: 'auth', query: { mode: 'register' } })
    return
  }

  loading.value = true
  try {
    const project = await workbench.createProject(text.slice(0, 30))
    workbench.reset()
    router.push({ name: 'workbench', params: { projectId: project.id }, query: { prompt: text } })
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.home {
  min-height: 100%;
  background: radial-gradient(1200px 500px at 50% -10%, #f0eefe 0%, #ffffff 60%);
}
.nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 18px 32px;
  max-width: 1200px;
  margin: 0 auto;
}
.nav-left {
  display: flex;
  align-items: center;
  gap: 28px;
}
.logo {
  font-weight: 800;
  font-size: 20px;
  letter-spacing: -0.5px;
}
.nav-links {
  display: flex;
  gap: 22px;
  color: var(--text-soft);
  font-size: 14px;
}
.nav-links a {
  cursor: pointer;
}
.nav-links a:hover {
  color: var(--text);
}
.nav-right {
  display: flex;
  align-items: center;
  gap: 10px;
}
.nav-email {
  font-size: 13px;
  color: var(--text-soft);
  margin-right: 4px;
}

.hero {
  max-width: 720px;
  margin: 0 auto;
  padding: 64px 24px 80px;
  text-align: center;
}
.avatars {
  display: flex;
  justify-content: center;
  margin-bottom: 28px;
}
.avatar {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 22px;
  margin-left: -8px;
  border: 3px solid #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}
.avatar:first-child {
  margin-left: 0;
}
.headline {
  font-size: 52px;
  line-height: 1.1;
  font-weight: 800;
  letter-spacing: -1.5px;
  margin: 0 0 18px;
}
.hl {
  background: linear-gradient(90deg, #635bff, #a855f7);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.subhead {
  font-size: 17px;
  color: var(--text-soft);
  margin: 0 auto 40px;
  max-width: 520px;
  line-height: 1.6;
}

.prompt-card {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 18px;
  box-shadow: var(--shadow);
  padding: 16px;
  text-align: left;
}
.prompt-input {
  width: 100%;
  border: none;
  outline: none;
  resize: none;
  font-size: 16px;
  line-height: 1.5;
  color: var(--text);
  background: transparent;
  padding: 6px 8px;
}
.prompt-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 8px;
}
.icon-btn {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  font-size: 18px;
  color: var(--text-soft);
  display: grid;
  place-items: center;
}
.icon-btn:hover {
  background: var(--bg-soft);
}
.spacer {
  flex: 1;
}

.examples {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
  margin-top: 22px;
}
.example-chip {
  padding: 7px 14px;
  border-radius: 999px;
  background: #fff;
  border: 1px solid var(--border);
  color: var(--text-soft);
  font-size: 13px;
}
.example-chip:hover {
  border-color: var(--brand);
  color: var(--brand);
}
</style>
