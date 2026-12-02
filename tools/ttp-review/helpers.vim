" Keep one file in Vim's argument list so :wq advances the Python walkthrough.
if !empty($TTP_REVIEW_HELPERS)
  call setloclist(0, json_decode($TTP_REVIEW_HELPERS))
endif
command! ReviewHelpers if empty(getloclist(0)) | echo 'No helper files for this item' | else | lopen | endif
