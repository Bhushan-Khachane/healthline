import NextAuth from "next-auth"
import CredentialsProvider from "next-auth/providers/credentials"

const handler = NextAuth({
  providers: [
    CredentialsProvider({
      name: "Credentials",
      credentials: {
        phone: { label: "Phone", type: "text" },
        password: { label: "Password", type: "password" },
      },
      async authorize(credentials) {
        try {
          const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
          const res = await fetch(`${apiUrl}/api/v1/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              phone: credentials?.phone,
              password: credentials?.password,
            }),
          })

          if (!res.ok) {
            return null
          }

          const data = await res.json()
          return {
            id: credentials?.phone || "",
            name: credentials?.phone,
            phone: credentials?.phone,
            accessToken: data.access_token,
          }
        } catch (error) {
          console.error("Auth error:", error)
          return null
        }
      },
    }),
  ],
  pages: {
    signIn: "/",
  },
  session: {
    strategy: "jwt",
  },
  callbacks: {
    async jwt({ token, user }) {
      if (user) {
        token.accessToken = user.accessToken
        token.phone = user.phone
      }
      return token
    },
    async session({ session, token }) {
      session.accessToken = token.accessToken as string
      session.phone = token.phone as string
      return session
    },
  },
})

export { handler as GET, handler as POST }
