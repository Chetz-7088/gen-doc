<script setup lang="ts">
import { ref } from "vue";
import API from "../services/api";
import { useRouter } from "vue-router";

const router = useRouter();

const name = ref("");
const email = ref("");
const password = ref("");

const register = async () => {

  const res = await API.post(
    "/auth/register",
    {
      name: name.value,
      email: email.value,
      password: password.value
    }
  );

  localStorage.setItem(
    "token",
    res.data.token
  );

  router.push("/");
};
</script>

<template>
  <div class="max-w-md mx-auto mt-20">

    <div class="bg-white p-8 rounded-2xl shadow">

      <h1 class="text-3xl font-bold mb-6">
        Register
      </h1>

      <input v-model="name" placeholder="Name" class="w-full border p-3 rounded mb-4" />

      <input v-model="email" placeholder="Email" class="w-full border p-3 rounded mb-4" />

      <input v-model="password" type="password" placeholder="Password" class="w-full border p-3 rounded mb-6" />

      <button @click="register" class="w-full bg-blue-600 text-white py-3 rounded-xl">
        Register
      </button>

      <p class="mt-6 text-center text-gray-600">

        Already have an account?

        <router-link to="/login" class="text-blue-600 font-semibold">
          Login
        </router-link>

      </p>

    </div>

  </div>
</template>