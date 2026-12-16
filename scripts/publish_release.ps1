$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

$tag = $env:GITHUB_REF_NAME
$repository = $env:GITHUB_REPOSITORY
$commit = $env:GITHUB_SHA
if ($tag -cnotmatch '^v[0-9]+\.[0-9]+\.[0-9]+(?:[-.]?(?:alpha|beta|rc)[0-9]+)?$') {
    throw "Unsupported release tag: $tag"
}

# The authenticated list includes drafts. A failed API request must stop the job.
function Get-TaggedRelease {
    $matchesForTag = @(gh api --paginate "repos/$repository/releases?per_page=100" --jq '.[] | {id, tag_name, draft, target_commitish}' |
        ForEach-Object { ConvertFrom-Json -InputObject $_ } |
        Where-Object { $_.tag_name -ceq $tag })
    if ($matchesForTag.Count -gt 1) {
        throw "Multiple releases match $tag"
    }
    $matchesForTag
}

$release = Get-TaggedRelease
if ($release -and -not $release.draft) {
    Write-Host "$tag is already published. Skipping publication."
    return
}

$version = $tag.Substring(1)
$exe = Get-Item -LiteralPath "build/Release/battery-analyzer_${version}_x64.exe"
if ($exe.PSIsContainer -or $exe.Length -eq 0) {
    throw "Expected a nonempty Windows executable: $($exe.FullName)"
}

$prerelease = $tag -match '(alpha|beta|rc)'
if (-not $release) {
    $createArgs = @('release', 'create', $tag, '--repo', $repository, '--verify-tag',
        '--target', $commit, '--draft', '--title', $tag)
    $notes = "docs/RELEASE_NOTES_$tag.md"
    if (Test-Path -LiteralPath $notes -PathType Leaf) {
        $createArgs += @('--notes-file', $notes)
    } else {
        $createArgs += '--generate-notes'
    }
    if ($prerelease) {
        $createArgs += '--prerelease'
    }
    gh @createArgs

    # A newly created draft can take a few seconds to appear in the release list.
    for ($attempt = 0; $attempt -lt 5; $attempt++) {
        $release = Get-TaggedRelease
        if ($release) {
            break
        }
        Start-Sleep -Seconds 2
    }
}

if (-not $release -or -not $release.draft -or $release.target_commitish -cne $commit) {
    throw "Expected a draft for $tag at commit $commit"
}

# Replacement is confined to this verified draft so an interrupted upload can be retried.
gh release upload $tag $exe.FullName --repo $repository --clobber
$digest = "sha256:$((Get-FileHash -LiteralPath $exe.FullName -Algorithm SHA256).Hash.ToLowerInvariant())"
$verified = @(gh api "repos/$repository/releases/$($release.id)/assets" --paginate --jq '.[] | {name, state, size, digest}' |
    ForEach-Object { ConvertFrom-Json -InputObject $_ } |
    Where-Object { $_.name -ceq $exe.Name -and $_.state -eq 'uploaded' -and $_.size -eq $exe.Length -and $_.digest -ceq $digest })
if ($verified.Count -ne 1) {
    throw "Uploaded executable failed verification for $tag"
}

$publishArgs = @('release', 'edit', $tag, '--repo', $repository, '--draft=false')
if (-not $prerelease) {
    $publishArgs += '--latest'
}
gh @publishArgs
