import NextAuth from "next-auth"

declare module "next-auth" {
  interface User {
    phone?: string
    accessToken?: string
  }

  interface Session {
    phone?: string
    accessToken?: string
  }
}

declare module "next-auth/jwt" {
  interface JWT {
    phone?: string
    accessToken?: string
  }
}
