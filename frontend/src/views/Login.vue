<script setup lang="ts">
import { ref } from "vue";
import API from "../services/api";
import { useRouter } from "vue-router";

const router = useRouter();

const email = ref("");
const password = ref("");

const loading = ref(false);

const error = ref("");

const login = async () => {

  try {

    loading.value = true;

    error.value = "";

    const res = await API.post(
      "/auth/login",
      {
        email: email.value,
        password: password.value
      }
    );
  
    localStorage.setItem(
      "token",
      res.data.token
    );
  
    router.push("/");
  } catch (err: any) {

    error.value = err.response?.data?.detail || "Login failed";
  } finally {
    loading.value = false;
  }

};
</script>

<template>
  <div class="max-w-md mx-auto mt-20">

    <div class="bg-white p-8 rounded-2xl shadow">

      <h1 class="text-3xl font-bold mb-6">
        Login
      </h1>

      <input
        v-model="email"
        placeholder="Email"
        class="w-full border p-3 rounded mb-4"
      />

      <input
        v-model="password"
        type="password"
        placeholder="Password"
        class="w-full border p-3 rounded mb-6"
      />

      <div v-if="error" class="text-red-500 mb-4">{{ error  }}</div>

      <button
        @click="login"
        :disabled="loading"
        class="w-full bg-blue-600 text-white py-3 rounded-xl"
      >
        {{ loading ? "Logging in..." : "Login"}}
      </button>

      <p class="mt-6 text-center text-gray-600">

        Don't have an account?

        <router-link
          to="/register"
          class="text-blue-600 font-semibold"
        >
          Register
        </router-link>

      </p>

    </div>

  </div>
</template>