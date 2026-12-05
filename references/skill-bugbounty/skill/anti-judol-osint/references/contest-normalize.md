# IMPHNEN contest URL recording

Panitia records a link after stripping:

- `http://` and `https://`
- a leading `www.`
- uppercase letters in the **hostname** only
- the query string after `?`
- the fragment after `#`
- a trailing `/`

The path is kept and is case-sensitive. `blog.example.id` is not
`example.id`. `example.id/produk` is not `example.id`.

Reject before submit:

- a port
- username or password in the URL
- a raw IPv4/IPv6 address
- `localhost` or loopback
- anything over 300 characters
- a non-`http`/`https` scheme

Submit `https://` + recorded form when the host answered on HTTPS, otherwise
the scheme that actually responded.

Use `scripts/normalize.py` rather than re-implementing this in a one-off
snippet.
