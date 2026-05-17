import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

export function middleware(request: NextRequest) {
    // Simple middleware to demonstrate structure. 
    // Real auth check often needs to check cookies or verify token serverside.
    // For MVP with client-side Firebase, we heavily rely on client-side checks, 
    // but middleware can redirect generic paths.

    // Example: if trying to access /doctor, ensure some cookie is present?
    // Since we use client-side firebase SDK, the token isn't automatically in cookies unless we set it.
    // We'll stick to client-side protection for now, but use Middleware for generic redirects if needed.

    return NextResponse.next();
}

export const config = {
    matcher: ["/doctor/:path*", "/patient/:path*"],
};
