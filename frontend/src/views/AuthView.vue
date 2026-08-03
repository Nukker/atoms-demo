<template>
  <div class="auth">
    <div class="auth-card">
      <router-link to="/" class="logo">⚛ Atoms</router-link>
      <div class="tabs">
        <button :class="['tab', { active: mode === 'login' }]" @click="mode = 'login'">
          登录
        </button>
        <button :class="['tab', { active: mode === 'register' }]" @click="mode = 'register'">
          注册
        </button>
      </div>

      <form class="form" @submit.prevent="submit">
        <label class="field">
          <span>邮箱</span>
          <input v-model="email" type="email" placeholder="you@example.com" autocomplete="email" />
        </label>
        <label class="field">
          <span>密码</span>
          <input
            v-model="password"
            type="password"
            placeholder="至少 6 位"
            autocomplete="current-password"
          />
        </label>

        <p v-if="error" class="error">{{ error }}</p>

        <button class="btn btn-primary submit" type="submit" :disabled="loading">
          {{ loading ? '处理中…' : mode === 'login' ? '登录' : '注册并开始' }}
        </button>
      </form>

      <p class="switch">
        <template v-if="mode === 'login'">
          还没有账号？<a @click="mode = 'register'">去注册</a>
        </template>
        <template v-else> 已有账号？<a @click="mode = 'login'">去登录</a> </template>
      </p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { http, ApiError } from '@/api/http'
import { useAuthStore } from '@/stores/auth'
import { useWorkbenchStore } from '@/stores/workbench'
import type { User } from '@/types'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const workbench = useWorkbenchStore()

const mode = ref<'login' | 'register'>(route.query.mode === 'login' ? 'login' : 'register')
const email = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function submit() {
  error.value = ''
  if (!email.value.trim() || password.value.length < 6) {
    error.value = '请输入有效邮箱和至少 6 位密码'
    return
  }
  loading.value = true
  try {
    const path = mode.value === 'login' ? '/auth/login' : '/auth/register'
    const data = await http.post<{ token: string; user: User }>(path, {
      email: email.value.trim(),
      password: password.value,
    })
    auth.setSession(data.token, data.user)
    await resume()
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : '操作失败，请重试'
  } finally {
    loading.value = false
  }
}

async function resume() {
  const pending = auth.consumePendingPrompt()
  if (pending) {
    const project = await workbench.createProject(pending.slice(0, 30))
    workbench.reset()
    router.push({
      name: 'workbench',
      params: { projectId: project.id },
      query: { prompt: pending },
    })
  } else {
    router.push({ name: 'home' })
  }
}
</script>

<style scoped>
.auth {
  min-height: 100%;
  display: grid;
  place-items: center;
  background: radial-gradient(1000px 500px at 50% -10%, #f0eefe 0%, #ffffff 60%);
  padding: 24px;
}
.auth-card {
  width: 100%;
  max-width: 400px;
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 20px;
  box-shadow: var(--shadow);
  padding: 32px;
  text-align: center;
}
.logo {
  font-weight: 800;
  font-size: 22px;
  display: inline-block;
  margin-bottom: 20px;
}
.tabs {
  display: flex;
  background: var(--bg-soft);
  border-radius: 12px;
  padding: 4px;
  margin-bottom: 24px;
}
.tab {
  flex: 1;
  padding: 9px;
  border-radius: 9px;
  font-weight: 600;
  color: var(--text-soft);
  font-size: 14px;
}
.tab.active {
  background: #fff;
  color: var(--text);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
}
.form {
  display: flex;
  flex-direction: column;
  gap: 16px;
  text-align: left;
}
.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.field span {
  font-size: 13px;
  color: var(--text-soft);
  font-weight: 500;
}
.field input {
  padding: 11px 13px;
  border: 1px solid var(--border);
  border-radius: 10px;
  font-size: 15px;
  outline: none;
  transition: border 0.15s;
}
.field input:focus {
  border-color: var(--brand);
}
.error {
  color: #dc2626;
  font-size: 13px;
  margin: -4px 0 0;
}
.submit {
  margin-top: 4px;
  padding: 12px;
}
.switch {
  margin: 20px 0 0;
  font-size: 13px;
  color: var(--text-soft);
}
.switch a {
  color: var(--brand);
  cursor: pointer;
  font-weight: 600;
}
</style>
