# Password Storage and Authentication Security

Applications must never store passwords in plain text. If a database leaks, plain text passwords expose users on every other site where they reused the same secret. Instead, applications store a password hash, a one-way transformation that cannot be reversed.

## Hashing versus encryption

Encryption is reversible with a key, whereas hashing is deliberately one-way. To verify a login, the application hashes the submitted password using the same parameters and compares the result with the stored hash. General purpose hash functions such as SHA-256 are too fast for this job, because attackers can test billions of guesses per second on a GPU. Password hashing algorithms are intentionally slow and tunable.

## bcrypt

bcrypt is a well-established password hashing function based on the Blowfish cipher. Each hash includes a random salt, so two users with the same password get different hashes, and precomputed rainbow tables become useless. The cost factor, also called work factor or rounds, sets how expensive hashing is; each increase of one doubles the time. A cost of 12 is a common default and takes a fraction of a second on modern servers. The salt and cost are embedded in the output string, so only one column is needed to store the result.

## The 72-byte limit

bcrypt only reads the first 72 bytes of the input. Longer passwords are silently truncated by some libraries, and others raise an error. Applications should either reject passwords longer than 72 bytes or pre-hash them, and should measure length in bytes after UTF-8 encoding, not in characters, because many characters take several bytes.

## Alternatives

Argon2 won the Password Hashing Competition in 2015 and is memory-hard, which makes GPU attacks more expensive. scrypt is another memory-hard function. Either is a good choice for new systems, but bcrypt remains acceptable when configured with a sufficient cost.

## Wider authentication practices

Enforce a minimum password length of at least eight characters. Return the same generic message, "Invalid email or password", for unknown emails and wrong passwords so attackers cannot discover which accounts exist. Add rate limiting or temporary lockouts to slow down brute force attempts. Always serve login pages over HTTPS, and consider multi-factor authentication for sensitive applications. Never log passwords, even in debugging output.
