/*
  OBLIVION OS starter YARA rules - small, generic, defensive.
  They flag test files and common indicators worth a closer look; a match is
  a lead for investigation, not proof of compromise.
*/

rule EICAR_Test_File
{
    meta:
        description = "EICAR antivirus test file"
    strings:
        $eicar = "X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
    condition:
        $eicar
}

rule Suspicious_Reverse_Shell_Oneliner
{
    meta:
        description = "Common reverse-shell one-liners in scripts"
    strings:
        $a = "bash -i >& /dev/tcp/" ascii
        $b = "nc -e /bin/sh" ascii
        $c = "nc -e /bin/bash" ascii
        $d = "socket.socket(socket.AF_INET" ascii
        $e = "os.dup2(s.fileno()" ascii
        $f = "/bin/sh -i" ascii
    condition:
        any of ($a, $b, $c) or ($d and $e) or ($f and ($d or $a))
}

rule Suspicious_Base64_Exec
{
    meta:
        description = "Decoding base64 and piping to a shell or interpreter"
    strings:
        $a = /base64 (-d|--decode)[^\n]{0,40}\|\s*(ba)?sh/ ascii
        $b = /eval\(base64_decode\(/ ascii nocase
        $c = /exec\(base64\.b64decode\(/ ascii
    condition:
        any of them
}

rule Linux_Cron_Persistence_Download
{
    meta:
        description = "Cron entries that download and run code"
    strings:
        $a = /\*\s+\*\s+\*\s+\*\s+\*[^\n]{0,80}(curl|wget)[^\n]{0,120}\|\s*(ba)?sh/ ascii
    condition:
        $a
}

rule Crypto_Miner_Strings
{
    meta:
        description = "Strings typical of cryptocurrency miners"
    strings:
        $a = "stratum+tcp://" ascii
        $b = "xmrig" ascii nocase
        $c = "--donate-level" ascii
    condition:
        any of them
}
