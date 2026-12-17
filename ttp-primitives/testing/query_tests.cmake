# Compile the query routines with the same compiler and runtime as the
# primitives (in particular, do not link musl objects into glibc Catch2).
function(add_query_tests extension)
  set(QUERY_TEST_SOURCE ../../testing/query_tests.c)
  if(extension STREQUAL "cpp")
    set_source_files_properties(${QUERY_TEST_SOURCE} PROPERTIES LANGUAGE CXX)
  endif()
  add_executable(query-tests ${QUERY_TEST_SOURCE}
    ../directory_enumeration/main.${extension}
    ../process_enumeration/main.${extension}
    ../dns_lookup/main.${extension})
  target_compile_definitions(query-tests PRIVATE PRIMITIVE_UNIT_TEST)
  if(WIN32)
    target_link_libraries(query-tests PRIVATE ws2_32)
  endif()
  file(MAKE_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/fixture/42")
  file(WRITE "${CMAKE_CURRENT_BINARY_DIR}/fixture/123status" "")
  foreach(query directory_enumeration process_enumeration dns_lookup)
    add_test(NAME unit_${query} COMMAND query-tests ${query})
  endforeach()
endfunction()
