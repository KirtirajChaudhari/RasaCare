from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
print(pwd_context.hash("@ RamBharose_106"))

# $argon2id$v=19$m=65536,t=3,p=4$CkHo3ZuzFqL0HuN8j1HKGQ$+biP4PdGAEQpVscJVT3pbfVW10M+Iqhe/Qq1zbTm7gE