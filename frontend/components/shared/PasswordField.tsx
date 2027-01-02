"use client";

import { useState, type InputHTMLAttributes } from "react";
import { Eye, EyeOff } from "lucide-react";

export function PasswordField({ id, style, ...input }: InputHTMLAttributes<HTMLInputElement>) {
    const [visible, show] = useState(false);
    const name = id === "rc-confirm" ? "confirmation password" : "password";
    return <div style={{position:"relative"}}>
        <input {...input} id={id} type={visible ? "text" : "password"}
            style={{...style, paddingRight:48}} />
        <button type="button" aria-controls={id} aria-pressed={visible}
            aria-label={(visible ? "Hide " : "Show ") + name}
            disabled={input.disabled}
            onClick={() => show(!visible)}
            style={{position:"absolute", right:0, top:"50%", transform:"translateY(-50%)",
                width:44, height:44, padding:0, display:"grid", placeItems:"center", margin:0,
                color:"#275949", background:"transparent", border:0, borderRadius:8, cursor:"pointer"}}>
            {visible ? <EyeOff aria-hidden size={19}/> : <Eye aria-hidden size={19}/>}
        </button>
    </div>;
}
